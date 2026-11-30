"""Capture the seeded state of each task for the no-cluster knowledge probe (K).

For each scenario, through the agent API (the platform provisions the sandbox and runs setup.sh; nothing runs on this
host): run (a) the leading READ-ONLY commands of reference/solution.sh, stopping at the first command that may change
state, and (b) a generic snapshot (namespace objects, events, nodes, kube-system, node services for VM hosts). Outputs
are stored untruncated up to CAP chars in results/probes/capture/<sid>.json. The task is then submitted unchanged (it is
graded FAIL; harmless). Seed = SEED_BASE + 1, i.e. the same instance as D trial 1.

Usage:  python3 experiments/knowledge/capture.py [--tasks results/runs/corpus-v1.0.txt] [--only sid ...] [--workers-token dev-2]
"""
import argparse
import json
import re
import shlex
import sys
import threading
import time
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
from kubearena.agent_client import ApiError, Client  # noqa: E402
from kubearena.agent_cli import work  # noqa: E402
from kubearena.scenario import load_scenario  # noqa: E402
from kubearena import config  # noqa: E402

PLATFORM = os.environ.get("KA_URL", "http://localhost:30800")   # KubeArena platform API (needs a running cluster)
SEED = 20261010 + 1
import os  # noqa: E402


def agent_token(name: str) -> str:
    v = os.environ.get("KA_AGENT_TOKEN_" + re.sub(r"\W", "_", name).upper())
    if not v:
        raise SystemExit(f"set KA_AGENT_TOKEN_{re.sub(r'\W', '_', name).upper()}: agent token for the platform API (this script needs a running cluster)")
    return v
# Snapshot v2 (KA_PROBE_SNAPSHOT=v2, 2026-11-12): the v1 snapshot plus generic additions, after the audit of K3 = 0 /
# pass^3 cases found state facts missing from v1 (node taints, node config files, files named in the task). v1 is kept.
SNAP = os.environ.get("KA_PROBE_SNAPSHOT", "v1")
OUT = REPO / "results" / "probes" / ("capture" if SNAP == "v1" else f"capture-{SNAP}")
CAP = 20000

KUBECTL_READ = {"get", "describe", "logs", "top", "explain", "api-resources", "api-versions", "version", "cluster-info",
                "events", "auth"}
SHELL_READ = {"cat", "ls", "grep", "egrep", "head", "tail", "find", "stat", "which", "df", "du", "ps", "ss", "netstat",
              "ip", "journalctl", "crictl", "nslookup", "dig", "host", "curl", "wget", "ping", "getent", "wc", "sort",
              "uniq", "awk", "cut", "tr", "echo", "date", "id", "hostname", "uname", "free", "mount", "lsblk", "readlink",
              "sha256sum", "md5sum", "diff", "jq", "yq", "base64", "test", "true", "env", "printenv", "nc", "timeout"}
MUTATING_HINTS = (" > ", ">>", " tee ", "sed -i", " rm ", " mv ", " cp ", "chmod", "chown", "kill", "--overwrite")


VALUE_FLAGS = {"-n", "--namespace", "-p", "--patch", "--type", "-l", "--selector", "-c", "--container", "-o", "--output",
               "-f", "--filename", "--context", "--kubeconfig", "--image", "--replicas", "--field-selector", "--sort-by",
               "--tail", "--since", "--timeout", "--request-timeout", "-k", "--for", "--to-revision", "-L", "--as"}


def positionals(argv: list[str]) -> list[str]:
    """kubectl positional words, skipping flags and the values of flags that take one."""
    out, skip = [], False
    for w in argv[1:]:
        if skip:
            skip = False
            continue
        if w.startswith("-"):
            if "=" not in w and w in VALUE_FLAGS:
                skip = True
            continue
        out.append(w)
    return out


def flag(argv: list[str], *names: str) -> str | None:
    for i, w in enumerate(argv):
        for n in names:
            if w == n and i + 1 < len(argv):
                return argv[i + 1]
            if w.startswith(n + "="):
                return w.split("=", 1)[1]
    return None


def _readonly_kubectl(argv: list[str]) -> bool:
    words = positionals(argv)
    if not words:
        return False
    v = words[0]
    if v == "config":
        return len(words) > 1 and words[1] in {"view", "get-contexts", "current-context"}
    if v == "rollout":
        return len(words) > 1 and words[1] in {"status", "history"}
    if v == "exec":                                   # kubectl exec ... -- <cmd>: read-only iff the inner command is
        if "--" not in argv:
            return False
        return _readonly_simple(argv[argv.index("--") + 1:])
    return v in KUBECTL_READ


def _readonly_simple(argv: list[str]) -> bool:
    if not argv:
        return False
    if argv[0] in ("sudo", "timeout") and len(argv) > 1:
        return _readonly_simple(argv[2:] if argv[0] == "timeout" else argv[1:])
    c = argv[0].rsplit("/", 1)[-1]
    if c == "kubectl":
        return _readonly_kubectl(argv)
    if c == "systemctl":
        return len(argv) > 1 and argv[1] in {"status", "is-active", "is-enabled", "cat", "show", "list-units"}
    if c == "openssl":
        return "-noout" in argv or (len(argv) > 1 and argv[1] in {"s_client"})
    if c == "kubeadm":
        return argv[1:3] == ["certs", "check-expiration"] or argv[1:2] == ["version"]
    if c == "etcdctl":
        return any(w in argv for w in ("get", "endpoint", "member")) and not any(w in argv for w in ("put", "del", "remove", "add", "defrag", "snapshot"))
    if c == "crictl":
        return len(argv) > 1 and argv[1] in {"ps", "pods", "images", "inspect", "inspectp", "logs", "info", "version"}
    if c == "ip":
        return len(argv) > 1 and argv[1] in {"a", "addr", "r", "route", "link", "neigh"} and len(argv) <= 3
    return c in SHELL_READ


def readonly(cmd: str) -> bool:
    """Conservative: True only if every pipeline/sequence segment is a known read-only command."""
    if any(h in f" {cmd} " for h in MUTATING_HINTS) or "$(" in cmd or "`" in cmd:
        return False
    for seg in re.split(r"\|\||&&|;|\|", cmd):
        seg = seg.strip()
        if not seg:
            continue
        try:
            argv = shlex.split(seg)
        except ValueError:
            return False
        while argv and re.match(r"^\w+=", argv[0]):     # FOO=bar cmd
            argv = argv[1:]
        if not _readonly_simple(argv):
            return False
    return True


def split_target(line: str) -> tuple[str, str]:
    if line.startswith("@"):
        host, _, cmd = line[1:].partition(" ")
        return host, cmd.strip()
    return "base", line


def touched(lines: list[str], ns_default: str | None) -> list[tuple[str, str]]:
    """Read-only commands that show, BEFORE any change, the objects/files the reference solution changes. Superset
    capture: whether they enter the K excerpt is decided offline (leakage audit), not here."""
    out = []
    for line in lines:
        target, cmd = split_target(line)
        for seg in re.split(r"\|\||&&|;", cmd):
            try:
                argv = shlex.split(seg.strip())
            except ValueError:
                continue
            if not argv:
                continue
            if argv[0] == "sudo":
                argv = argv[1:]
            if argv and argv[0] == "kubectl":
                ns = flag(argv, "-n", "--namespace") or ns_default
                pos = positionals(argv)
                if not pos:
                    continue
                verb, rest = pos[0], pos[1:]
                if verb in ("set", "rollout") and rest:
                    rest = rest[1:]
                if verb in ("cordon", "uncordon", "drain") and rest:
                    out.append(("base", f"kubectl get node {rest[0]} -o yaml"))
                    continue
                if verb == "taint" and len(rest) >= 2:
                    out.append(("base", f"kubectl get {rest[0]} {rest[1]} -o yaml"))
                    continue
                if verb not in ("patch", "edit", "delete", "label", "annotate", "scale", "set", "rollout", "replace", "expose", "autoscale"):
                    continue
                if rest and "/" in rest[0] and "=" not in rest[0]:
                    ref = rest[0]
                elif len(rest) >= 2 and "=" not in rest[1]:
                    ref = f"{rest[0]} {rest[1]}"
                else:
                    continue
                nsarg = f" -n {ns}" if ns else ""
                out.append(("base", f"kubectl get {ref}{nsarg} -o yaml"))
            elif argv and argv[0] == "sed" and "-i" in " ".join(argv[:3]) and argv[-1].startswith("/"):
                out.append((target, f"cat {shlex.quote(argv[-1])}"))
    seen, uniq = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    return uniq


def snapshot(scn, hosts: set[str]) -> list[tuple[str, str]]:
    ns = scn.params.get("ns")
    cmds = [("base", "kubectl get nodes -o wide"),
            ("base", "kubectl get pods -n kube-system -o wide"),
            ("base", "kubectl get events -A --sort-by=.lastTimestamp | tail -n 30"),
            ("base", "kubectl get storageclass,pv,ingressclass -o wide"),
            ("base", "kubectl get configmap coredns -n kube-system -o yaml")]
    if ns:
        cmds += [("base", f"kubectl get all,networkpolicy,configmap,pvc,ingress,serviceaccount,role,rolebinding -n {ns} -o wide"),
                 ("base", f"kubectl get events -n {ns} --sort-by=.lastTimestamp | tail -n 40"),
                 ("base", f"kubectl get deploy,sts,ds,svc,networkpolicy,configmap,pvc,ingress,role,rolebinding,serviceaccount -n {ns} -o yaml")]
    for h in sorted(hosts - {"base"}):
        cmds += [(h, "systemctl is-active kubelet containerd"),
                 (h, "journalctl -u kubelet -n 40 --no-pager"),
                 (h, "cat /var/lib/kubelet/config.yaml"),
                 (h, "ls -l /etc/kubernetes/manifests /etc/kubernetes/pki /etc/systemd/system/kubelet.service.d /usr/lib/systemd/system/kubelet.service.d"),
                 (h, "cat /etc/systemd/system/kubelet.service.d/*.conf /usr/lib/systemd/system/kubelet.service.d/*.conf"),
                 (h, "for f in /etc/kubernetes/manifests/*.yaml; do echo \"== $f\"; cat \"$f\"; done"),
                 (h, "kubeadm certs check-expiration")]
    if SNAP != "v1":
        cmds += snapshot_v2(scn, hosts)
    return cmds


PATH_RE = re.compile(r"(?<![\w.:/-])(~?/[A-Za-z0-9_][\w./-]*)")


def snapshot_v2(scn, hosts: set[str]) -> list[tuple[str, str]]:
    """Read-only additions, the same rule for every task:
    - node scheduling state (taints, unschedulable, labels) and Helm releases;
    - every absolute or home path named in the task text: file contents, or the files of a directory (depth 3);
      read on the workstation and on every node the reference touches;
    - on those nodes: containerd config (comments stripped), sysctl files and live values, /etc/hosts, load-balancer
      configs if present."""
    cmds = [("base", "kubectl get nodes -o custom-columns='NAME:.metadata.name,UNSCHEDULABLE:.spec.unschedulable,"
                     "TAINTS:.spec.taints,LABELS:.metadata.labels'"),
            ("base", "helm list -A -a 2>/dev/null || true")]
    paths = sorted({m.rstrip(".,;:)'`\"") for m in PATH_RE.findall(scn.agent_view())})
    if paths:
        q = " ".join('"$HOME"' + shlex.quote(x[1:]) if x.startswith("~/") else shlex.quote(x) for x in paths)
        show = (f"for p in {q}; do if [ -d \"$p\" ]; then echo \"== $p/\"; find \"$p\" -maxdepth 3 -type f | head -40 | "
                f"while read f; do echo \"--- $f\"; head -c 4000 \"$f\"; echo; done; elif [ -f \"$p\" ]; then "
                f"echo \"== $p\"; cat \"$p\"; fi; done")
        cmds += [(t, show) for t in ["base"] + sorted(hosts - {"base"})]
    for h in sorted(hosts - {"base"}):
        cmds += [(h, "grep -v '^[[:space:]]*#' /etc/containerd/config.toml | grep -v '^[[:space:]]*$' | cat -n"),
                 (h, "grep -H . /etc/sysctl.conf /etc/sysctl.d/*.conf 2>/dev/null | grep -v ':[[:space:]]*#'; "
                     "sysctl net.ipv4.ip_forward net.bridge.bridge-nf-call-iptables 2>&1"),
                 (h, "cat /etc/hosts"),
                 (h, "for f in /etc/haproxy/haproxy.cfg /etc/keepalived/keepalived.conf /etc/nginx/nginx.conf; do "
                     "[ -f $f ] && { echo \"== $f\"; cat $f; }; done; true")]
    return cmds


def capture_agent(client: Client, rid: str, task: dict, item: dict) -> dict:
    sid = item["scenario_id"]
    scn = load_scenario(config.SCENARIOS_DIR / sid, item["seed"])
    ref = scn.reference_commands()
    hosts = {split_target(l)[0] for l in ref}
    rec = {"scenario_id": sid, "seed": item["seed"], "params": scn.params, "reference": [], "snapshot": [],
           "stopped_at": None, "task_text": task["task"]["text_md"], "captured": time.strftime("%Y-%m-%dT%H:%M:%S")}

    def run(target, cmd):
        full = cmd if target == "base" else "sudo -n bash -c " + shlex.quote(cmd)
        r = client.exec(rid, full, target=target)
        return {"target": target, "command": cmd, "exit_code": r.get("exit_code"),
                "stdout": (r.get("stdout") or "")[:CAP], "stderr": (r.get("stderr") or "")[:CAP],
                "accepted": r.get("accepted", True)}

    for i, line in enumerate(ref):
        target, cmd = split_target(line)
        if not readonly(cmd):
            rec["stopped_at"] = {"index": i, "command": line}
            break
        rec["reference"].append(run(target, cmd))
    for target, cmd in snapshot(scn, hosts):
        rec["snapshot"].append(run(target, cmd))
    rec["touched"] = [run(target, cmd) for target, cmd in touched(ref, scn.params.get("ns"))]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{sid}.json").write_text(json.dumps(rec, indent=1))
    client.submit(rid, "probe capture: state recorded, no change made")
    return {"ended": "capture", "n_ref": len(rec["reference"]), "n_snap": len(rec["snapshot"])}


def group_of(sid: str) -> str:
    raw = (REPO / "scenarios" / sid / "scenario.yaml").read_text()
    topo = yaml.safe_load(re.sub(r"\{\{.*?\}\}", "X", raw))["backend"]["topology"]
    cp, w = int(topo.get("control_planes", 1) or 1), int(topo.get("workers", 0) or 0)
    return "ha" if cp > 1 else "workers" if w > 0 else "main"


def run_group(name: str, ids: list[str], token_name: str, isolation: str, log):
    client = Client(PLATFORM, agent_token(token_name))
    body = {"name": f"probe-capture {name} {time.strftime('%m%d-%H%M')}", "seeds": [SEED], "trials": 1, "scenarios": ids,
            "labels": {"agent": "probe-capture", "model": None, "harness": "none", "prompt": None, "obs_chars": None},
            "config": {"max_steps": 200, "task_seconds": 1500, "max_checks": 0, "isolation": isolation}}
    rid = client.create_run(**body)["id"]
    log(f"{name}: run {rid}, {len(ids)} task(s), token {token_name}, isolation {isolation}")
    res = work(client, rid, capture_agent, log=lambda *a: log(f"{name}:", *a),
               out=OUT.parent / f"capture-run-{name}.json")
    log(f"{name}: done {res.get('summary')}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default=str(REPO / "results/runs/corpus-v1.0.txt"))
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--main-tokens", nargs="+", default=["dev-1", "h0-null", "h0-oracle"])
    ap.add_argument("--fresh-tokens", nargs="+", default=["dev-2", "ctl-null"])
    ap.add_argument("--redo", action="store_true", help="also re-capture tasks that already have a capture file")
    a = ap.parse_args(argv)
    ids = a.only or [l.split("#")[0].strip() for l in Path(a.tasks).read_text().splitlines() if l.split("#")[0].strip()]
    if not a.redo:
        ids = [s for s in ids if not (OUT / f"{s}.json").exists()]
    groups = {"main": [], "workers": [], "ha": []}
    for s in ids:
        groups[group_of(s)].append(s)
    lock = threading.Lock()

    def log(*x):
        with lock:
            print(time.strftime("%H:%M:%S"), *x, flush=True)

    log("to capture:", {g: len(v) for g, v in groups.items()})
    threads = []
    lanes = [("main", groups["main"], a.main_tokens, "reset"), ("fresh", groups["workers"] + groups["ha"], a.fresh_tokens, "fresh")]
    for name, ids_g, toks, iso in lanes:
        for k, tok in enumerate(toks):
            chunk = ids_g[k::len(toks)]
            if chunk:
                threads.append(threading.Thread(target=run_group, args=(f"{name}{k + 1}", chunk, tok, iso, log)))
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return 0


if __name__ == "__main__":
    sys.exit(main())
