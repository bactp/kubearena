# KubeArena

KubeArena evaluates LLM agents on Kubernetes infrastructure management. An agent works on a real cluster
through a terminal; when it submits, an independent verifier checks the final cluster state against the task's
state criteria and returns PASS or FAIL. The agent's own claim of success is never used.

This repository is the artifact of the paper

> P. B. Ta and Y. Kim, "KubeArena: Intervention-Based Evaluation of LLM Agents for Dependable Management of
> Cloud-Native Infrastructure," IEEE/IFIP NOMS 2027 (under review).

It contains:

| Path | Content |
|---|---|
| [`scenarios/`](scenarios/) | the 158 tasks of the paper (task text, setup, verifier criteria, reference solution, wrong-fix scripts) |
| [`src/kubearena/`](src/kubearena/) | the platform: sandbox providers (KubeVirt, kind), Agent API, verifier, reference agent harness |
| [`deploy/`](deploy/), [`scripts/`](scripts/) | manifests and scripts to build the testbed and deploy the platform |
| [`experiments/`](experiments/) | data collection: the run driver (`run_agents.py`) and the knowledge/plan probe scripts (`knowledge/`); need a cluster and LLM endpoints |
| [`results/`](results/) | data: run records (`runs/`), probe outputs (`probes/`), audit labels (`audit/`), and the generated `tables/` and `figures/` |
| [`analysis/`](analysis/) | scripts that regenerate every table and figure of the paper from `results/` |

## Reproducing the paper

Four levels, from cheap to expensive. Levels 0 and 1 need no API key.

| Level | Needs | Time | Shows |
|---|---|---|---|
| 0. Regenerate tables and figures | Python 3.11+ | minutes | every number in the paper follows from the released run records |
| 1. Check a task and its verifier | Docker, kind, kubectl | ~10 min per task | setup works, the reference solution PASSes, every wrong fix FAILs |
| 2. Run an agent on a task | level 1 + your own OpenAI-compatible endpoint | minutes per task | the harness runs end to end with any model |
| 3. Rebuild the full testbed | bare-metal cluster with KubeVirt, GPU model serving | days | rerun the full evaluation |

### Level 0: tables and figures

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-analysis.txt
PYTHON=.venv/bin/python bash analysis/reproduce.sh
```

The outputs are written to `results/tables/` and `results/figures/`. [`analysis/README.md`](analysis/README.md) maps
each table, figure and number of the paper to the script and output file that produce it.

### Levels 1 and 2: on a laptop

See [`docs/reproduce-local.md`](docs/reproduce-local.md). Object-level tasks (backend class `kind`) run in a
local kind cluster. Node-level tasks (kubelet, static pods, certificates, etcd, systemd) need virtual machines
and therefore level 3.

API keys are never stored in the repository. Copy [`.env.example`](.env.example) to `.env` and set your own
endpoint and key; any OpenAI-compatible server (vLLM, Ollama, a hosted API) works.

### Level 3: full testbed

See [`docs/deploy-kubevirt.md`](docs/deploy-kubevirt.md): management cluster, KubeVirt sandboxes booted from a
golden image, platform deployment, agent tokens, and the run protocol of the paper (30 steps and 1,500 s per
task, observations clipped to 3,000 characters, temperature 0, at most 4,096 output tokens, three trials).

Model APIs and serving stacks change over time, so a rerun need not give the same numbers. The released run
records in `results/` are the evidence for the paper; level 0 recomputes the paper from them.

## Architecture

[`docs/architecture.md`](docs/architecture.md) describes the components (Sandbox Manager, Agent API, verifier)
and the task format.

## License

Code: Apache-2.0 ([`LICENSE`](LICENSE)). Tasks under `scenarios/`: CC BY 4.0 (see
[`scenarios/README.md`](scenarios/README.md)). The task corpus carries a canary string; please keep it out of
training data.

## Citation

See [`CITATION.cff`](CITATION.cff).

## Contact

Phuong Bac Ta and Younghan Kim (corresponding author), School of Electronic Engineering, Soongsil University,
Seoul, Korea.
