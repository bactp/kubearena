# Data collection (needs a cluster and LLM endpoints)

Everything here produces the data in `results/`; it calls LLM APIs and a running KubeArena platform. The tables and
figures of the paper are regenerated from the released data by `analysis/reproduce.sh` without any of this.

| Path | Produces |
|---|---|
| `run_agents.py` | the execution trials D under `results/runs/` (described below) |
| `knowledge/` | the knowledge and plan probes under `results/probes/` (see the end of this file) |

## Run driver (execution trials D)

`run_agents.py` runs one model on a task list for trials 1 to 3, split over several agent tokens (one sandbox per token).
It drives `kubearena.agent_cli` (harness H0) unchanged, as a subprocess; it only fixes the protocol, splits the
work, resumes and merges. The design is described in the docstring at the top of `run_agents.py`. The full procedure,
including the testbed it needs, is in [`docs/deploy-kubevirt.md`](../docs/deploy-kubevirt.md).

## Protocol (fixed)

| Setting | Value |
|---|---|
| Harness | H0 (`--agent model --harness h0`), system prompt `api-p1` (`api-p1-tools` with native tool calls) |
| Budget per task | 30 steps (commands), 1,500 s |
| Observation | each output stream clipped to 3,000 characters (head two thirds, tail one third) |
| Decoding | temperature 0, at most 4,096 output tokens |
| Reply format | native tool calls (`--tools`: `run_shell`, `submit`) for gpt-oss-20b, gpt-oss-120b, Gemma-4-31B, Mistral-Small-3.2, Llama-3.3-70B, Qwen2.5-72B; fenced shell block or `SUBMIT:` line for Qwen3.5-27B (thinking off through `chat_template_kwargs`) |
| Trials | 3; trial t uses seed 20261010 + t for every model, so trial t of two models sees the same task instance |
| Isolation | single-node tasks share one sandbox per token, reset between tasks (`--isolation reset`); tasks with workers or three control planes get a new sandbox each (`--isolation fresh`) |

The model names in `PROFILES` are sent as the `model` field of each request, so the endpoint must serve the
models under these names (or add a profile with your names; keep the protocol settings).

## Commands

```bash
set -a; . ./.env; set +a          # KA_URL, KA_TOKEN_DIR, KA_LLM_BASE_URL, KA_LLM_API_KEY (see .env.example)
python experiments/run_agents.py split  --model gpt-oss-20b --tasks scenarios/tasks-158.txt   # show the split, run nothing
python experiments/run_agents.py run    --model gpt-oss-20b --tasks scenarios/tasks-158.txt
python experiments/run_agents.py status --model gpt-oss-20b
python experiments/run_agents.py redo   --model gpt-oss-20b     # items ended by the harness or platform, or INVALID
python experiments/run_agents.py merge  --model gpt-oss-20b
```

Resuming is the same `run` command again: runs are found on the platform by name, finished ones are skipped and
open ones continued. Output goes to `runs/agents/<model>/` (change it with `--root`); `t<trial>.json` is the merged
result of a trial. The released runs of the paper are in `results/runs/<model>/` with the same layout.

Agent tokens are read from `$KA_TOKEN_DIR/agent-<name>.token` (default directory `~/.kubearena/tokens`); the
default token names are `bench-<model>-a` and `bench-<model>-b` (`--tokens` sets others).

## Agent code used for the paper

The paper's runs pinned the agent code with `--agent-ref` to a development commit whose agent files
(`agent_cli.py`, `agent_client.py`, `models.py`) have the digest `af544fb024606ee5` (recorded in every
`split.json` and `t<trial>-<part>.agent.json` under `results/runs/`). The `src/` shipped here differs from that
commit only by (a) an optional `monitor` hook in `agent_cli.py` used by later escalation experiments, which is
`None` for every agent_cli invocation and leaves the H0 loop unchanged, and (b) the default platform URL of
`agent_cli --url`. The digest that `run_agents.py` records for this tree is therefore different. `--agent-ref` needs a git
checkout and is not usable in this artifact.

Differences of `run_agents.py` from the version used for the paper: endpoints, keys and token files come from environment
variables instead of lab-specific defaults; the default output root is `runs/agents` instead of `results/runs`;
default token names are generated per model. The split, protocol, resume, redo and merge logic is unchanged.

## Knowledge and plan probes (`knowledge/`)

| Script | Produces |
|---|---|
| `capture.py` | cluster state snapshots used as probe input (`results/probes/capture*/`) |
| `plans.py` | written plans for the plan condition |
| `probe.py` | `k/` (recognition, written plans) and `judge/` |
| `kexec.py` | `kexec/` |
| `run_plan.py` | `dplan/`, `dreroll/`, `dgate/`, `dplangate/` |

Keys and endpoints come from environment variables only (`ANTHROPIC_API_KEY`, `KA_LLM_API_KEY`, `KA_OSS120_API_KEY`,
`KA_LLM_BASE_URL`, `KA_OSS120_BASE_URL`, `KA_URL`, `KA_AGENT_TOKEN_<NAME>`); a missing one stops the script with an error.
