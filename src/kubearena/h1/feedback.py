"""Execution feedback: classify a failed command and say what kind of failure it is, without solving the task."""
from __future__ import annotations

import re

# (category, pattern on stderr+stdout, hint). First match wins; the hint names the failure, never the fix of a task.
RULES: list[tuple[str, re.Pattern, str]] = [
    ("command_not_found", re.compile(r"command not found|No such file or directory: '?\w+'?$", re.M),
     "The program is not installed on this host, or the path is wrong. Check the host (`# on: ...`) and use `which`."),
    ("needs_root", re.compile(r"permission denied|operation not permitted|must be run as root|are you root", re.I),
     "A permission error on the node. Node commands run as the exam user: prefix with `sudo` when root is needed."),
    ("forbidden", re.compile(r"\(Forbidden\)|is forbidden", re.I),
     "The API refused the request for this identity (RBAC). Check which user or ServiceAccount the command runs as."),
    ("not_found", re.compile(r"\(NotFound\)|not found|doesn't have a resource type", re.I),
     "The object or resource type does not exist under that name. List what exists first (`kubectl get <kind> -A`, "
     "`kubectl api-resources`), and check the namespace."),
    ("already_exists", re.compile(r"AlreadyExists|already exists", re.I),
     "The object exists already. Inspect it and change it (`patch`, `apply`) instead of creating it again."),
    ("immutable", re.compile(r"field is immutable|may not change|cannot be updated|Forbidden: updates to", re.I),
     "That field cannot be changed in place. The object has to be recreated (export it, edit the copy, delete, apply)."),
    ("invalid_field", re.compile(r"unknown field|strict decoding error|ValidationError|is invalid|Invalid value|"
                                 r"error validating|cannot unmarshal", re.I),
     "The API rejected the object as invalid. Read the field path in the error and check it with `kubectl explain <kind>.<field>`."),
    ("conflict", re.compile(r"the object has been modified|Conflict", re.I),
     "The object changed since it was read. Read it again and retry the change."),
    ("bad_usage", re.compile(r"unknown flag|unknown command|unknown shorthand|flag needs an argument|required flag|"
                             r"invalid argument|error: must specify|accepts at most", re.I),
     "The command line itself is malformed. Check the syntax with `<command> --help`."),
    ("connection", re.compile(r"connection refused|Unable to connect to the server|i/o timeout|no route to host|"
                              r"TLS handshake timeout", re.I),
     "The API server or service did not answer. Check that the component is running (node, static pods, kubelet) before retrying."),
    ("yaml", re.compile(r"error converting YAML|yaml: line \d+|mapping values are not allowed", re.I),
     "The YAML does not parse. Check indentation and quoting of the document you applied."),
    ("timeout", re.compile(r"timed out waiting|context deadline exceeded", re.I),
     "The operation did not finish in time. Look at the object's status and events to see what it waits for."),
]


def classify(result: dict) -> tuple[str, str] | None:
    """-> (category, hint) for a failed result, or None when the command succeeded or nothing matches."""
    if result.get("timed_out"):
        return "exec_timeout", ("The command was killed after the time limit. Do not wait on long or interactive "
                                "programs; use `--timeout`, `timeout N cmd`, or check status instead of watching.")
    if result.get("exit_code") in (0, None):
        return None
    text = (result.get("stderr") or "") + "\n" + (result.get("stdout") or "")[-2000:]
    for cat, pat, hint in RULES:
        if pat.search(text):
            return cat, hint
    return None


def norm_cmd(cmd: str) -> str:
    return re.sub(r"\s+", " ", cmd.strip())


class FeedbackState:
    """Per task: remembers failed commands to point out a repeated failure."""

    def __init__(self):
        self.failed: dict[str, int] = {}

    def note(self, command: str, target: str, result: dict) -> str | None:
        """The feedback block to append to the observation, or None."""
        parts = []
        c = classify(result)
        if c:
            parts.append(f"[feedback: {c[0]}] {c[1]}")
        if result.get("exit_code") not in (0, None) or result.get("timed_out"):
            key = target + "|" + norm_cmd(command)
            self.failed[key] = self.failed.get(key, 0) + 1
            if self.failed[key] >= 2:
                parts.append(f"[feedback: repeated] This exact command has now failed {self.failed[key]} times. "
                             "Change the approach instead of retrying it.")
        return "\n".join(parts) or None
