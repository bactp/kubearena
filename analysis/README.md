# Reproducing the paper numbers (level 0: Python only)

Everything here runs offline from the released data in `results/`. No cluster, no container runtime, no LLM or network access is needed.

## Requirements

Python 3.12 (tested with 3.12.13) and the pinned packages in `requirements-analysis.txt`:

    python3 -m venv .venv && . .venv/bin/activate
    pip install -r requirements-analysis.txt

## Reproduce

From the repository root:

    PYTHON=.venv/bin/python bash analysis/reproduce.sh

It takes about one minute. It regenerates the tables in `results/tables/` (overwriting the shipped copies) and the figures
in `results/figures/`. Set `PYTHON=/path/to/python` to use a specific interpreter. The scripts import the scenario loader from
`src/kubearena` (the script adds `src/` to `PYTHONPATH`).

Shipped outputs were checked against the paper's source runs: all tables are byte-identical except `regression.md`,
where bootstrap/regression floats differ in the fourth decimal.

## Layout

| Path | Content |
|---|---|
| `main_results.py`, `regression.py`, `failure_classes.py`, `domains_and_severity.py`, `robustness_checks.py`, `cost.py`, `mode_validation.py`, `verifier_audit.py`, `corpus_stats.py` | one script per group of tables; each writes `results/tables/<name>.md` (`mode_validation.py` and `verifier_audit.py` share `mode-validation.md`) |
| `figures/` | `fig2` to `fig5` scripts, writing `results/figures/fig*.pdf` |
| `lib/` | modules imported by the scripts: `runs.py` (merge of run records, regrade, failure class), `data.py` (loaders, strata, bootstrap statistics), `paired.py` and `attribution.py` (knowledge x execution pairing, failure attribution), `claim_classifier.py` (claim of success), `traces.py` and `audit_samples.py` (traces and audit samples) |
| `reproduce.sh` | runs everything |

The two task sets: the corpus has 162 tasks, the analysis set has 158 (the 4 tasks listed in `results/runs/verifier-defects.txt`
are excluded). The scripts use the 158 by default; `--all-tasks` selects all 162 where a script takes it.

## Paper item to script to output

| Paper item | Script | Output |
|---|---|---|
| Task Corpus subsection: 158 tasks, 74/84, 91/67, 2-19 and 1,183 criteria, 388/388 self-tests, 403 wrong fixes; Table `tab:corpus` | `corpus_stats.py` | `results/tables/corpus-stats.md` |
| Main results: K_rec, K_plan, K_exec, pass@1, pass^3, any-of-3, per stratum; Fig. `fig:kd` (a) | `main_results.py` | `results/tables/main-results.md` (section D); `results/figures/fig2.pdf` |
| Fig. `fig:kd` (b): K_exec vs trial-1 disagreements | same | `main-results.md` (K-exec x D@1 off-diagonals); `fig2.pdf` |
| Table `tab:viol`: what failed runs violate, and how they report | same | `main-results.md` (section B) |
| Response classes (retry-recoverable, plan-responsive, persistent); Fig. `fig:attr` | same; `failure_classes.py` | `main-results.md` (section A); `results/tables/failure-classes.md`; `fig3.pdf` |
| Projected episode success of the three operating modes, decision at theta = 0.9; Fig. `fig:modes` | same | `main-results.md` (section C); `fig4.pdf` |
| Observed retry success used to check the projection | `mode_validation.py` | `results/tables/mode-validation.md` (first part) |
| Per-domain K_plan and pass^3; Fig. `fig:domains` | `domains_and_severity.py` | `results/tables/domains-and-severity.md` (section A); `fig5.pdf` |
| Severity, report reliability, paired bootstrap, Spearman | `domains_and_severity.py`, `robustness_checks.py` | `domains-and-severity.md` (B-F), `robustness-checks.md` (A-C) |
| Regression and association statistics | `regression.py` | `results/tables/regression.md` |
| Table `tab:cost`: tokens and time per model | `cost.py`; `robustness_checks.py` (section D, runs that enter the analysis) | `results/tables/cost.md`; `robustness-checks.md` |
| Verifier audit: false acceptance 1/48 (2.1%), false rejection 4.4% of 259 failed runs | `verifier_audit.py` | `results/tables/mode-validation.md` (second part, rows `local+158`) |

Figures 2-5 (`figures/fig*_*.py`) keep their plotted values as constants, each with a comment naming the table
and section it was copied from; they do not read the `.md` files. The architecture figure (`fig:arch`) is a drawing, not data.
`tab:models` (serving configuration) is a description, not a computed result.

## Layout of `results/`

- `runs/<model>/`: execution records of the 158-task study (D) for the 8 models: per-trial result JSON
  (`t<k>-<run>.json`), with `.agent.json` (agent-side log) and `.harness.json` (harness-side log) per run, and `split.json`.
  `runner.log` files and `logs/` directories are not included. `analysis/lib/runs.py` is the shared loader.
  `runs/registry.csv` lists the corpus (one row per task, with domain, reset kind and self-test counts),
  `corpus-v1.0.txt` the task ids, `verifier-defects.txt` the 4 excluded tasks, `verifier-audit-failures.csv` the audited failed runs,
  `strata-v1.0.tsv` the platform/workload stratum and curriculum mapping of each task.
- `probes/`: the knowledge and plan probes. `k/` (recognition and written plans), `judge/` (judge grades),
  `kexec/` (plan executed once), `dplan/`, `dreroll/`, `dgate/`, `dplangate/` (execution with a supplied plan, re-run, gating).
- `audit/{fa,fr}-audit.csv`: the verifier audit labels (false acceptance, false rejection).
- `tables/`, `figures/`: generated by `reproduce.sh`.
- Internal endpoint addresses were replaced by `<redacted-endpoint>` / `<redacted-host>` in the released records.

## Data collection (documentation only)

The scripts that produced `results/runs/` and `results/probes/` are in `experiments/` (see `experiments/README.md`). They call
LLM APIs and a running KubeArena platform, so `reproduce.sh` does not use them.
