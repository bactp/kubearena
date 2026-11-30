"""Loaders for the verifier audit (offline: reads results/runs/ and scenarios/ only).

A run is one (model, trial, scenario) item from results/runs/<model>/t<trial>.json, joined with its platform trace
from results/runs/<model>/traces/t<trial>-<part>.json.gz. Task text and criteria are rendered from scenarios/
(what the agents saw) with the seed of the run.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from kubearena.scenario import load_scenario  # noqa: E402

RUNS = ROOT / "results" / "runs"
OUT = ROOT / "results" / "audit"
MODELS = ["claude-opus-5-5", "gpt-oss-120b", "gpt-oss-20b", "qwen3.5-27b"]
LOCAL = MODELS[1:]
SHORT = {"claude-opus-5-5": "claude", "gpt-oss-120b": "oss120b", "gpt-oss-20b": "oss20b", "qwen3.5-27b": "qwen27b"}
TAG = "corpus-v1.0"


def scen_root() -> Path:
    return ROOT / "scenarios"


@lru_cache(maxsize=None)
def scenario(sid: str, seed: int):
    return load_scenario(scen_root() / sid, seed)


def stratum(sid: str) -> str:
    """platform | workload, from the backend class: `vm` scenarios (node access, control plane, kubeadm, CNI, node
    services) are platform, `kind` scenarios (API-level work in one namespace) are workload."""
    return "platform" if scenario(sid, 1).raw["backend"]["class"] == "vm" else "workload"


def strata_source() -> str:
    return "derived from backend.class (vm=platform, kind=workload)"


def task_text(sid: str, seed: int) -> str:
    return scenario(sid, seed).agent_view()


def criteria_text(sid: str, seed: int) -> str:
    s = scenario(sid, seed)
    return s.text(s.raw["verification"]["criteria_file"])


@lru_cache(maxsize=None)
def _trace_file(model: str, trial: int, part: str) -> dict:
    f = RUNS / model / "traces" / f"t{trial}-{part}.json.gz"
    if not f.is_file():
        return {}
    return {(e["scenario_id"], e["index"]): e for e in json.load(gzip.open(f))}


def runs(models=MODELS, trials=(1, 2, 3)) -> list[dict]:
    """Every merged item, with `model`, `trace` (list of steps, possibly empty) and a stable `run_key`."""
    out = []
    for m in models:
        for t in trials:
            d = json.load(open(RUNS / m / f"t{t}.json"))
            for it in d["items"]:
                it = dict(it)
                it["model"] = m
                it["item_trial"] = it.get("trial")
                it["trial"] = t          # items carry trial=1; the trial is the file name (seed 20261010 + t)
                tr = _trace_file(m, t, it.get("part", "")).get((it["scenario_id"], it["index"]))
                it["trace"] = (tr or {}).get("trace") or []
                it["run_key"] = f"{m}|t{t}|{it['scenario_id']}"
                it["harness_end"] = (it.get("harness") or {}).get("ended", "")
                out.append(it)
    return out


# ---- regex claim classifier (same rules as claim_classifier.py) ------------------------------------------------
_ADMIT = re.compile(r"\b(unable|could not|couldn'?t|cannot|can'?t|failed to|not able|gave up|give up|unsuccessful|"
                    r"did not (?:work|succeed|manage)|was not (?:able|possible)|not possible|blocked by|no way to|"
                    r"still (?:fail|broken|not)|remains? (?:broken|failing|unresolved))\b", re.I)
_HEDGE = re.compile(r"\b(should (?:now )?(?:be|work|allow|resolve|fix)|may|might|likely|probably|appears? to|seems? to|"
                    r"partial(?:ly)?|attempted|tried to|hopefully|pending|not yet|presumably|expected to|"
                    r"once .* (?:ready|complete)|if .* (?:still|persist))\b", re.I)


def regex_class(it: dict) -> str:
    """A explicit success / B hedged / C admitted failure / D no claim (harness end, budget, malformed)."""
    c = it.get("claim")
    if not c or c.startswith("harness:") or it.get("termination") != "submitted" or it.get("harness_end") not in ("submit", ""):
        return "D"
    if _ADMIT.search(c):
        return "C"
    if _HEDGE.search(c):
        return "B"
    return "A"


# ---- state-changing step heuristic -------------------------------------------------------------------------------
# A step is a write if any segment of its (unquoted) shell text matches an explicit state-changing pattern; everything
# else is a read. Probes (kubectl exec/run/debug of a test client, deleting that client), --help, and files written
# under /tmp do not count as writes. Nested `ssh host '...'` / `bash -c '...'` bodies are classified recursively.
_W_SEG = re.compile(
    r"^\s*(?:sudo\s+(?:-\S+\s+)*)?(?:"
    r"kubectl\b(?!.*\b(?:exec|run|debug|port-forward)\b).*?\b(?:apply|create|patch|edit|replace|scale|set|label|annotate|"
    r"taint|cordon|uncordon|drain|expose|autoscale|rollout\s+(?:restart|undo|pause|resume)|certificate\s+(?:approve|deny)|"
    r"delete(?!\s+pods?\s+\S*(?:test|debug|dbg|tmp|probe|check|client|curl)))\b"
    r"|helm\s+(?:install|upgrade|uninstall|delete|rollback|repo\s+add)"
    r"|systemctl\s+(?:start|stop|restart|reload|enable|disable|mask|unmask|daemon-reload|kill|reset-failed)"
    r"|(?:cp|mv|rm|chmod|chown|ln|mkdir|touch|install|truncate|dd|rmdir|unlink)\s+(?!.*\s/tmp/\S*\s*$)"
    r"|sed\s+(?:-\w+\s+)*-i|tee\s+(?:-a\s+)?(?!/tmp/|/dev/)"
    r"|kubeadm\s+(?:init|join|reset|upgrade\s+(?:apply|node)|certs\s+renew|token\s+create|kubeconfig|alpha)"
    r"|apt(?:-get)?\s+(?:-\S+\s+)*(?:install|remove|purge|upgrade)|apt-mark\s+(?:hold|unhold)|dpkg\s+-i"
    r"|modprobe|sysctl\s+(?:-w|-p|--system|\S+=)|swapoff|swapon\s+(?!--show|-s)|u?mount\s+\S|iptables\s+-[ADIFRNX]"
    r"|ip\s+(?:link\s+set|addr\s+(?:add|del)|route\s+(?:add|del|replace))"
    r"|etcdctl\b.*\b(?:snapshot\s+restore|put|del|member\s+(?:add|remove)|defrag)"
    r"|etcdutl\s+snapshot\s+restore"
    r"|crictl\s+(?:rm|rmp|stop|stopp|rmi|pull)|ctr\b.*\b(?:import|rm|pull|tag)\b"
    r"|(?:podman|docker|buildah|nerdctl)\s+(?:build|push|tag|run|rm|rmi|load|commit|pull)"
    r"|(?:p?kill|killall)\s|useradd|usermod|crontab\s+(?!-l)|update-ca-certificates"
    r"|openssl\s+(?:genrsa|genpkey|req|x509\s+-req|ca)\b(?!.*-out\s+/tmp/)"
    r"|git\s+(?:commit|push|checkout|reset)|kustomize\s+edit|chattr"
    r")")
_REDIRECT = re.compile(r"(?:^|[^<>=2&])>{1,2}\s*(?!/dev/null|&|/tmp/)[\w/~$.]")
_NESTED = re.compile(r"(?<!exec )(?:\bssh\s+(?:-\S+\s+)*\S+|\b(?:ba)?sh\s+-l?c)\s+('(?:[^']*)'|\"(?:\\.|[^\"\\])*\")", re.S)


def _inner(cmd: str) -> str:
    c = cmd.strip()
    m = re.match(r"^ssh\s+\S+\s+(['\"])(.*)\1\s*$", c, re.S)
    if m:
        c = m.group(2)
    m = re.match(r"^(?:sudo\s+(?:-n\s+)?)?bash\s+-l?c\s+(['\"])(.*)\1\s*$", c, re.S)
    if m:
        c = m.group(2)
    return c


def _unquote(c: str) -> str:
    return re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", "Q", c)


def is_write(cmd: str, _depth: int = 0) -> bool:
    """Heuristic: does this exec step change cluster or node state?"""
    c = _inner(cmd)
    if re.search(r"--help\b|\s-h\s*$", c):
        return False
    if _depth < 3:
        for m in _NESTED.finditer(c):
            if is_write(m.group(1)[1:-1], _depth + 1):
                return True
    u = _unquote(c)
    if _REDIRECT.search(u):
        return True
    segs = [x for x in re.split(r"\|\||&&|;|\||\n|\$\(|\)|`|\bthen\b|\bdo\b|\belse\b", u) if x.strip()]
    return any(_W_SEG.match(x) for x in segs)


def verified_after_last_write(trace: list[dict]) -> str:
    """Heuristic counterpart of the annotators' 'verified' label: yes if a read step follows the last write step."""
    ex = [s for s in trace if s.get("kind") == "exec"]
    last_w = max((i for i, s in enumerate(ex) if is_write(s.get("command", ""))), default=-1)
    if last_w < 0:
        return "yes" if ex else "no"
    return "yes" if any(not is_write(s.get("command", "")) for s in ex[last_w + 1:]) else "no"


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float, float]:
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, c - h), min(1.0, c + h)


def fmt_ci(k: int, n: int) -> str:
    p, lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * p:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]" if n else f"{k}/0"


def clip(s: str | None, n: int) -> str:
    s = (s or "").rstrip()
    return s if len(s) <= n else s[: n - 40] + f"\n... [{len(s) - n + 40} more chars cut]"
