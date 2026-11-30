"""Observability: a compact cluster snapshot at the start of a task, and events after a failed command.

Probes are ordinary exec calls: they count against the task's step budget and appear in the platform trace.
"""
from __future__ import annotations

import re
import shlex

_NS = [re.compile(r"namespaces? `([a-z0-9][a-z0-9-]*)`", re.I), re.compile(r"(?:-n|--namespace)[ =]([a-z0-9][a-z0-9-]*)")]
SYSTEM_NS = {"default", "kube-system", "kube-public", "kube-node-lease"}


def task_namespaces(text: str, limit: int = 3) -> list[str]:
    seen: list[str] = []
    for pat in _NS:
        for ns in pat.findall(text):
            if ns not in seen and ns not in SYSTEM_NS:
                seen.append(ns)
    return seen[:limit]


def snapshot_command(namespaces: list[str]) -> str:
    """One shell script: nodes, unhealthy pods, recent warnings, and the objects of the task's namespaces."""
    lines = [
        "echo '## nodes'; kubectl get nodes -o wide 2>&1 | cut -c1-160",
        "echo '## pods not Running/Succeeded (all namespaces)'; kubectl get pods -A --no-headers "
        "--field-selector=status.phase!=Running,status.phase!=Succeeded 2>&1 | head -20",
        "echo '## recent Warning events (all namespaces)'; kubectl get events -A --field-selector type=Warning "
        "--sort-by=.lastTimestamp --no-headers 2>&1 | tail -12 | cut -c1-220",
    ]
    for ns in namespaces:
        q = shlex.quote(ns)
        lines.append(f"echo '## namespace {ns}'; kubectl get all,cm,secret,pvc,ingress,networkpolicy,sa,role,rolebinding,"
                     f"resourcequota,limitrange -n {q} 2>&1 | grep -v '^kube-root-ca.crt' | head -60 | cut -c1-200")
    return "\n".join(lines)


def events_command(namespace: str) -> str:
    q = shlex.quote(namespace)
    return (f"kubectl get events -n {q} --sort-by=.lastTimestamp --no-headers 2>&1 | tail -8 | cut -c1-220")


def namespace_of(command: str, default: list[str]) -> str | None:
    m = re.search(r"(?:-n|--namespace)[ =]([a-z0-9][a-z0-9-]*)", command)
    if m:
        return m.group(1)
    return default[0] if default else None
