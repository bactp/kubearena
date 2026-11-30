"""Shared loaders and statistics for the paper analyses. Offline only: reads results/runs/ and the scenario tree
(scenarios/, the 158 tasks of the corpus). No platform or model calls.

Runs are merged exactly as lib/runs.py does (delta/fixed sub-runs, can-i regrade, harness-ended rule,
frozen case list), so every pass rate here equals runs.py's on the same subset.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "results" / "runs"
TAG = "corpus-v1.0"
sys.path.insert(0, str(ROOT / "analysis"))
from lib import runs as A  # noqa: E402  (lib/runs.py: merge, regrade, klass, valid)

# Display order = pass@1 rank on all cases.
MODELS = ["claude-opus-5-5", "gpt-oss-120b", "qwen3.5-27b", "gpt-oss-20b"]
LABEL = {"claude-opus-5-5": "Claude Opus 5.5", "gpt-oss-120b": "gpt-oss-120b", "qwen3.5-27b": "Qwen3.5-27B",
         "gpt-oss-20b": "gpt-oss-20b"}
STRATA = ["platform", "workload"]
CASES_FILE = RUNS / "corpus-v1.0.txt"
DEFECTS_FILE = RUNS / "verifier-defects.txt"
STRATA_TSV = RUNS / "strata-v1.0.tsv"

# Okabe & Ito (2008) / Wong (2011, Nat. Methods 8:441) colour-blind-safe palette, fixed order per entity.
OI = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73", "vermillion": "#D55E00", "sky": "#56B4E9",
      "purple": "#CC79A7", "yellow": "#F0E442", "grey": "#999999", "black": "#000000"}
MODEL_COLOR = {"claude-opus-5-5": OI["blue"], "gpt-oss-120b": OI["orange"], "qwen3.5-27b": OI["green"],
               "gpt-oss-20b": OI["purple"]}

BOOT_N = 10000
BOOT_SEED = 20261106


def read_list(path: Path) -> list[str]:
    return [ln.split()[0] for ln in path.read_text().splitlines() if ln.strip() and not ln.lstrip().startswith("#")]


def cases() -> list[str]:
    return read_list(CASES_FILE)


def defects() -> dict[str, str]:
    """scenario -> class (verifier-defect | task-ambiguity), from results/runs/verifier-defects.txt."""
    out = {}
    for ln in DEFECTS_FILE.read_text().splitlines():
        if ln.strip() and not ln.lstrip().startswith("#"):
            sid, kl = ln.split()[:2]
            out[sid] = kl
    return out


@lru_cache(maxsize=None)
def tag_file(rel: str) -> str:
    """A file of the released corpus (scenarios/ holds the 158 tasks of corpus-v1.0)."""
    f = ROOT / rel
    if not f.is_file():
        raise FileNotFoundError(f"{TAG}:{rel}")
    return f.read_text()


def detemplate(text: str):
    return yaml.safe_load(re.sub(r"\{\{.*?\}\}", "X", text))


@lru_cache(maxsize=None)
def scenario_raw(sid: str) -> dict:
    return detemplate(tag_file(f"scenarios/{sid}/scenario.yaml"))


@lru_cache(maxsize=None)
def criteria_class(sid: str) -> dict[str, str]:
    """criterion id -> failure_class, from verify/criteria.yaml at the tag."""
    doc = detemplate(tag_file(f"scenarios/{sid}/verify/criteria.yaml")) or {}
    return {c["id"]: c.get("failure_class") or "unclassified" for c in doc.get("criteria", [])}


@lru_cache(maxsize=None)
def strata() -> dict[str, dict]:
    with STRATA_TSV.open() as fh:
        return {r["scenario_id"]: r for r in csv.DictReader(fh, delimiter="\t")}


def stratum(sid: str) -> str:
    return strata()[sid]["stratum"]


def load_runs(models=MODELS) -> tuple[list[dict], list[dict]]:
    """(final items, replaced attempts). Each item gets model, trial, run_key (model|tN|scenario, the key used by
    results/audit/), stratum. Final items are the ones runs.py grades; replaced attempts are earlier
    attempts of the same (scenario, trial) lost to env/harness errors and re-run."""
    cs = set(cases())
    items, replaced = [], []
    for m in models:
        d = RUNS / m
        trials = A.load_model(d, [d / "delta", d / "fixed"], cs)
        for t, dd in sorted(trials.items()):
            for it in dd["items"]:
                items.append({**it, "model": m, "trial": t, "run_key": f"{m}|t{t}|{it['scenario_id']}"})
            for it in dd.get("replaced", []):
                if it["scenario_id"] in cs:
                    replaced.append({**it, "model": m, "trial": t, "run_key": f"{m}|t{t}|{it['scenario_id']}"})
    st = strata() if STRATA_TSV.exists() else {}
    for it in items + replaced:
        it["stratum"] = st.get(it["scenario_id"], {}).get("stratum")
    return items, replaced


# ---- statistics ------------------------------------------------------------------------------------------------------
def per_case(items: list[dict]) -> dict[str, list[int]]:
    """scenario -> list of 0/1 over its valid trials (runs.valid)."""
    out: dict[str, list[int]] = {}
    for it in items:
        if A.valid(it):
            out.setdefault(it["scenario_id"], []).append(int(it["outcome"] == "PASS"))
    return out


def boot_idx(n: int, nboot: int = BOOT_N, seed: int = BOOT_SEED) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, n, size=(nboot, n))


def mean_ci(x: np.ndarray, nboot: int = BOOT_N, seed: int = BOOT_SEED) -> tuple[float, float, float]:
    """Mean of per-task values and its 95% percentile bootstrap CI, resampling tasks."""
    x = np.asarray(x, float)
    if len(x) == 0:
        return float("nan"), float("nan"), float("nan")
    bs = x[boot_idx(len(x), nboot, seed)].mean(axis=1)
    return float(x.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def stats(items: list[dict], k: int = 3) -> dict:
    pc = per_case(items)
    rates = np.array([np.mean(v) for v in pc.values()]) if pc else np.array([])
    p1, lo, hi = mean_ci(rates)
    full = [v for v in pc.values() if len(v) >= k]
    allk = np.array([float(all(v)) for v in full])
    pk, pklo, pkhi = mean_ci(allk)
    return {"tasks": len(pc), "runs": sum(len(v) for v in pc.values()), "pass1": p1, "pass1_ci": [lo, hi],
            "passk": pk, "passk_ci": [pklo, pkhi], "k_tasks": len(full),
            "passk_any": float(np.mean([any(v) for v in full])) if full else float("nan")}


def paired_diff(items_a: list[dict], items_b: list[dict]) -> dict:
    """pass@1(a) - pass@1(b) over the tasks both have, 95% paired bootstrap CI over tasks."""
    a, b = per_case(items_a), per_case(items_b)
    common = sorted(set(a) & set(b))
    d = np.array([np.mean(a[s]) - np.mean(b[s]) for s in common])
    m, lo, hi = mean_ci(d)
    p = float(np.mean(d[boot_idx(len(d))].mean(axis=1) <= 0)) if len(d) else float("nan")
    return {"tasks": len(common), "diff": m, "ci": [lo, hi], "p_le_0": p}


def f2(x, nd=2) -> str:
    return "–" if x != x else f"{x:.{nd}f}"


def ci(c, nd=2) -> str:
    return f"[{f2(c[0], nd)}, {f2(c[1], nd)}]"


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=str) + "\n")


def mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8,
                         "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7, "pdf.fonttype": 42,
                         "ps.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#444444", "axes.linewidth": 0.6, "grid.color": "#dddddd",
                         "grid.linewidth": 0.5, "hatch.linewidth": 0.6})
    return plt
