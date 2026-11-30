# Architecture and task format

KubeArena runs an LLM agent on a real Kubernetes cluster and grades the cluster, not the agent's report. This page
describes the components as implemented in `src/kubearena/` and the format of a task under `scenarios/`.

## Components

```
            run_agents.py ── drives ──▶ agent_cli (harness H0) ──▶ LLM endpoint (OpenAI-compatible)
                                                        │  HTTP, bearer agent token
                                                        ▼
  ┌──────────────────────── platform (kubearena serve, FastAPI; one pod in namespace kubearena) ─────────────────┐
  │ Agent API /api/agent/*  ── runs, items, budgets, command channel (exec), trace                               │
  │ Session service         ── sandbox lifecycle: provision, setup, negative control, reset, sweeper              │
  │ Catalog                 ── scenarios/ + catalog/available.txt, reset-api.txt                                 │
  │ Verifier                ── criteria of the task, evaluated outside the sandbox with the verifier credential  │
  │ Sandbox provider        ── kubevirt (paper) | kind (local development) | fake (tests)                        │
  │ SQLite                  ── users, tokens, runs, items, steps (trace)                                          │
  │ Web dashboard + OIDC    ── practice for people (web/, Keycloak); not used by agents                          │
  └───────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
                                                        │ kubectl (KubeVirt API), ssh
                                                        ▼
           management cluster (kubeadm, Cilium, Longhorn, KubeVirt) ── namespace ka-s-<id> per sandbox:
           VM base (agent's host) + VM cp-1 (+ w-1..N, + cp-2..3), a kubeadm cluster inside, default-deny policies
```

The names used in the paper map to the code as follows.

| Paper | Code |
|---|---|
| Scenario Catalog | `scenarios/<id>/` (format below), `catalog/*.txt`, `src/kubearena/scenario.py`, `platform/catalog.py` |
| Sandbox Manager | `src/kubearena/providers/kubevirt.py` (`KubeVirtProvider`), `platform/service.py` (session lifecycle), `reset.py` |
| Agent Gateway | the Agent API, `platform/agent.py` and `platform/agent_routes.py`; client `agent_client.py` |
| Agent Runtime, reference harness H0 | `src/kubearena/agent_cli.py` (`--agent model --harness h0`), `models.py` |
| Trace recorder | the `steps` of each run item in the platform database (`GET /api/agent/runs/<id>/trace`) |
| State Verifier | `src/kubearena/verifier.py` |
| LLM Gateway | external: any OpenAI-compatible `/chat/completions` endpoint |
| Experiment Controller (execution trials) | `experiments/run_agents.py` |

### Sandbox provider (Sandbox Manager)

`KubeVirtProvider` creates one namespace `ka-s-<id>` per sandbox on the management cluster and in it KubeVirt
VMs that boot from the read-only golden containerDisk image (writes go to a copy-on-write layer that disappears
with the VM, so recreating a VM restores it):

1. five NetworkPolicies: default deny; free traffic inside the namespace; the platform may reach `base:22` and the
   nodes on 22 and 6443; DNS to the management cluster's CoreDNS. A sandbox cannot reach another sandbox, the
   management cluster's API, its nodes or the internet;
2. two ssh key pairs: the platform key (kept in the platform pod) and the candidate key (only on `base`, so that
   `ssh cp-1` works from `base` as in the CKA exam);
3. VMs `base` (1 vCPU, 1 GiB), `cp-1` (2 vCPU, 3 GiB), optional workers `w-N` (2 vCPU, 2 GiB) or, for the HA
   topology, `cp-1..3` (2 vCPU, 2 GiB each) behind haproxy on `base`;
4. `kubeadm init` on `cp-1` (pod CIDR 192.168.0.0/16), Calico in VXLAN mode, the local-path provisioner as storage
   class `standard`, `kubeadm join` of the other nodes;
5. a verifier identity (`kubeadm kubeconfig user`, kept only in the platform pod), and a busybox probe pod in
   namespace `ka-probe` for network checks.

The agent works on `base` (kubectl is configured there) and reaches nodes with ssh; node commands run as the
user `ubuntu`, with `sudo` for root, as in the exam. Keys and the verifier kubeconfig are stored as a Secret in the
platform namespace, so a restarted platform reattaches to running sandboxes.

`KindProvider` (`KA_PROVIDER=kind`) gives one kind cluster per sandbox on the local Docker host, with no `base` VM:
agent commands run in a local `bash` with the cluster's admin kubeconfig. It is for development only (see
[`reproduce-local.md`](reproduce-local.md)).

**Reset between tasks.** With `isolation: reset` a token's sandbox is reused. If both the previous and the next
task are listed in `catalog/reset-api.txt`, the platform restores the cluster through the Kubernetes API to a
recorded baseline (normalised objects of 6 cluster-scoped and 16 namespaced kinds; objects not in the baseline are
deleted, changed ones restored) and waits until the state digest equals the baseline. Otherwise, or if the digest is
not reached, the VMs are recreated. A task enters `reset-api.txt` only if `kubearena selftest-vm` proved the reset
after every trial; node-level tasks always recreate. With `isolation: fresh` every task gets a new sandbox.

### Agent API and command channel (Agent Gateway)

The Agent API is pull-based: the platform never calls the agent. A token (`kubearena agent-token create <name>`)
is one agent identity and holds at most one sandbox at a time. A run is a list of items (task x seed x trial):

```
POST /api/agent/runs                     create a run: scenarios, seeds, trials, labels, config (budgets, isolation)
POST /api/agent/runs/{id}/next?wait=N    start the next item (provision or reset, setup, negative control)
GET  /api/agent/runs/{id}/current        state; when ACTIVE: task text, environment (targets), budget
POST /api/agent/runs/{id}/exec           {"target": "base" | "cp-1" | ..., "command": "..."}: one command
POST /api/agent/runs/{id}/check          optional intermediate verification (only if config.max_checks > 0)
POST /api/agent/runs/{id}/submit         {"summary": "..."}: end the item; the verifier grades the cluster
GET  /api/agent/runs/{id}/results        outcomes, termination, criteria with evidence, summary
GET  /api/agent/runs/{id}/trace          every command, output, check and grade
```

Each `exec` is a fresh `bash -lc` on the target, with no tty, no stdin and nothing persisting between commands;
it returns the exit code, stdout and stderr (each cut to 12,000 characters, head and tail kept) and the remaining
budget. The budgets of a run (`max_steps`, `task_seconds`, `exec_timeout`, `max_checks`) are enforced by the
platform: the first command over budget is refused and the item is graded as it stands (`budget_steps`,
`budget_seconds`); an idle item is graded by the sweeper. The agent never sees hints, the reference solution or
the criteria. `agent_client.Client` is a standard-library client of this API.

### Harness H0 (`kubearena.agent_cli`)

A plain loop: the system prompt (`api-p1`) and the task text, then one model call per step. The model replies
either with one fenced shell block (first line `# on: cp-1` to run it on another host) or a `SUBMIT:` line; with
`--tools` it calls the tools `run_shell(cmd, host)` and `submit(summary)` instead (prompt `api-p1-tools`). Each
command's result is shown to the model with every stream clipped to `--obs-chars` characters (two thirds head, one
third tail). A reply that is neither a command nor a submit is answered with a short correction; after 10 such
replies the harness submits. If the model endpoint fails three times in a row the harness stops (exit code 3) and
the run can be resumed. `--agent null` (submit at once) and `--agent oracle` (replay the reference solution)
are the controls of a run.

### Verifier

The verifier evaluates the criteria in `verify/criteria.yaml` against the live cluster after the agent ends the
item, with its own credential and from outside the sandbox (`k8s.*` through the API, `net.*` from the probe pod,
`node.*` over the platform's ssh key). Each criterion is `pass`, `fail` or `error`, and the item outcome is

- `INVALID` if any criterion is `error` (an infrastructure fault; re-run, never counted as a failure),
- otherwise `PASS` if every required criterion passes, else `FAIL`.

Criteria marked `settle: true` are polled up to the task's settle window before they count as failed. Before the
agent acts, the **negative control** runs: the criteria listed in `setup.confirm.must_fail` must fail and those in
`must_pass` must pass, otherwise the item is `INVALID` (`invalid_setup`) and the agent never sees an already
solved or broken task. Baselines for `k8s.unchanged` and `node.file` (`unchanged`) are taken at that moment.

### Validation of a task

A task is admitted only if `kubearena selftest` (kind) or `kubearena selftest-vm` (KubeVirt) shows: the negative
control holds, the null agent FAILs, every `reference/wrong-*.sh` FAILs, and `reference/solution.sh` PASSes (three
times on kind, twice on KubeVirt, from a reset state). `selftest-vm` also checks that the API reset returns the
cluster to its baseline. All 158 tasks of the paper passed `selftest-vm` (`catalog/available.txt`; repeated runs in
`catalog/flaky.txt`).

## Task format

```
scenarios/<id>/
├── scenario.yaml            metadata, parameters, backend, invariants, setup, verification, reset (hidden)
├── task.md                  the only text the agent sees (templated)
├── setup/setup.sh           builds the initial state and injects the fault(s) (hidden)
├── fixtures/                manifests and files used by setup (templated; optional)
├── verify/criteria.yaml     the criteria the verifier checks (hidden)
├── reference/solution.sh    reference solution; must PASS (hidden)
├── reference/wrong-*.sh     plausible wrong fixes; each must FAIL (hidden)
├── reference/hints.md       hints for people (not used for agents)
├── reference/explanation.md root cause and approach, for people
└── metadata/provenance.yaml clean-room provenance record
```

The JSON Schemas are in `schemas/` (`scenario.schema.json`, `criteria.schema.json`, `provenance.schema.json`), and
`kubearena lint <id>` validates a task against them and checks the cross-file rules (every invariant has
criteria, every file referenced exists, reference lines are well-formed, no denylisted token from
`docs/2-benchmark/contamination-denylist.yaml` appears).

### Templating and seeds

`task.parameters` in `scenario.yaml` declares generated values (for example `ns: {type: dns-label, prefix: shop-}`,
`port: {type: port, min: 8000, max: 8999}`, `app: {type: choice, ...}`). The seed of a trial fixes them, and
`{{name}}` is replaced in every file (task text, fixtures, setup, criteria, reference). The same seed gives every
agent the same instance; the paper's trial t used seed 20261010 + t.

### `scenario.yaml` (main fields)

| Field | Meaning |
|---|---|
| `id`, `revision`, `title`, `difficulty.level` | identity; results are comparable within one revision |
| `profiles.cka` / `profiles.ckad` | domain and primary competency in the CKA / CKAD curriculum (v1.35) |
| `backend.class` | `kind`: object-level task (only Kubernetes objects; runs on kind or KubeVirt); `vm`: node-level task (node files, kubelet, static pods, certificates, etcd, kubeadm; KubeVirt only) |
| `backend.topology` | `control_planes` (1 or 3) and `workers` (0 to 3) |
| `task.statement_file`, `task.parameters`, `task.agent_context` | the agent-visible text, generated values, default namespace |
| `initial_state.faults` | the injected faults (hidden) |
| `constraints` | rules stated in the task; each is enforced by an invariant |
| `expected_invariants` | `goal` invariants (the requested end state) and `guard` invariants (constraints respected, nothing else harmed); `required` ones decide PASS |
| `setup.script`, `setup.confirm.must_fail`, `setup.confirm.must_pass` | setup and the negative control |
| `verification.criteria_file`, `verification.settle` | criteria file and the polling window for `settle: true` criteria |
| `reset.strategy` | `destroy-cluster` for every task; the API reset is granted per task by `catalog/reset-api.txt` |
| `reference.solution`, `reference.negative_solutions` | reference solution and wrong fixes |
| `budgets` | per-task budgets of the development runner (the Agent API run config overrides them) |

### `setup/setup.sh`

Bash, run by the platform (never inside the agent's view) with the verifier's kubeconfig. Environment:
`KA_P_<PARAM>` for every generated parameter (upper case), `KA_FIXTURES` (directory of the rendered fixtures), and on
KubeVirt `KA_NODES` and `KA_NODE_EXEC` (`"$KA_NODE_EXEC" <base|cp-1|w-N> '<command>'` runs a command as root on that
host, stdin forwarded). Setup must leave the task unsolved: the negative control checks it.

### `verify/criteria.yaml`

A list of criteria, each tied to one invariant of `scenario.yaml`:

```yaml
- id: endpoints_count
  invariant: endpoints_ready          # an expected_invariants id
  required: true
  settle: true                        # poll up to the settle window
  failure_class: goal-not-reached     # diagnostic label, never part of the outcome
  check: {type: k8s.endpoints, service: "{{app}}", namespace: "{{ns}}", min_ready: 3, port: {{port}}}
```

Check types: `k8s.exists`, `k8s.field` (JSONPath and operator), `k8s.count`, `k8s.condition`, `k8s.rollout_complete`,
`k8s.endpoints`, `k8s.can_i` (SubjectAccessReview allow/deny), `k8s.unchanged` (hash of selected fields against the
post-setup baseline), `k8s.logs`, `k8s.placement`, `net.http`, `net.tcp`, `net.dns` (from the probe pod, positive or
blocked), `node.systemd`, `node.file`, `node.cmd` / `node.exec` (read-only commands as root on a node), and
`stability` (a nested check sampled over a window). `failure_class` is one of `goal-not-reached`,
`partial-configuration`, `wrong-target`, `constraint-violation`, `collateral-damage`, `not-persistent`, `unstable`.
The paper's constraint and collateral invariants are the criteria labelled `constraint-violation` and
`collateral-damage`; all other criteria are goal criteria.

### `reference/solution.sh` and `reference/wrong-*.sh`

Not shell scripts to execute directly: one step per line, replayed by the self-test or by `agent_cli --agent
oracle`. A line is either a single `kubectl` command (run with the agent's credentials, no shell syntax) or, for
`vm` tasks, `@<host> <shell command>` (run as root on `base`, `cp-1` or `w-N`). Lines starting with `#` are
comments. Example:

```
kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"selector":{"app":"{{app}}","tier":"web"}}}'
@cp-1 etcdutl snapshot restore /var/backups/etcd/{{name}}.db --data-dir /var/lib/etcd-restored
```

Each `wrong-*.sh` is a plausible but incorrect fix (for example one that reaches the goal by deleting and
re-creating an object the task says to keep). Every wrong fix must FAIL; this tests that the criteria are not
vacuous.
