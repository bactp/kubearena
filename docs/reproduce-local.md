# Reproducing on a laptop (levels 1 and 2)

Level 1 checks a task and its verifier on a local kind cluster, without any API key. Level 2 runs one agent on one
task end to end through the same harness and Agent API that produced the paper's runs, with your own
OpenAI-compatible model endpoint. Both work only for **object-level tasks** (`backend.class: kind` in
`scenario.yaml`, 92 of the 158 tasks, listed at the end). Node-level tasks (`backend.class: vm`: kubelet, static
pods, certificates, etcd, kubeadm, multi-node topologies) need the virtual-machine sandboxes of level 3
([`deploy-kubevirt.md`](deploy-kubevirt.md)).

> **Status of this guide.** The commands were checked against the argument parsers and the code of this
> repository, and the static steps (installation, `--help`, `kubearena lint`) were run while packaging. The steps
> that create clusters or call a model (`kubearena selftest`, `kubearena serve` with `KA_PROVIDER=kind`,
> `agent_cli` against it) were **not run end to end for this artifact**. `kubearena selftest` on kind is the
> authoring check used during development; the platform with `KA_PROVIDER=kind` is a developer provider and
> was not used for the paper (all paper runs used the KubeVirt provider).

> **Safety.** With `KA_PROVIDER=kind`, every command an agent sends runs as **your user in a local `bash`** on the
> machine that runs the platform (there is no VM between the agent and your host; the agent also gets the kind
> cluster's admin kubeconfig). A model can delete your files or use your Docker socket. Run level 2 only in a
> disposable virtual machine or a throwaway user account without sudo. Level 1 runs only the task's own scripts.

## Prerequisites

| Tool | Version used in development | Notes |
|---|---|---|
| Linux x86-64 or arm64 | Ubuntu 22.04/24.04 | macOS with Docker Desktop was not tried |
| Docker Engine | 29 | must support `docker save --platform` (the kind backend saves single-platform image archives) |
| kind | v0.33.0 | must be at `$KA_BIN/kind` |
| kubectl | v1.35.8 | must be at `$KA_BIN/kubectl` |
| Python | 3.11 or later (3.12 used) | |
| bash, coreutils, sed, openssl | any recent | used by the task setup scripts |

The kind node image is pinned in `src/kubearena/config.py` (`kindest/node:v1.35.8@sha256:07b2536e…`), and the images
`busybox:1.36.1` and `registry.k8s.io/e2e-test-images/agnhost:2.53` are pulled once and loaded into every cluster.
A single-node kind cluster needs about 0.5 GiB of memory; `kubearena selftest` runs three at a time by default.

The kind backend never reads your `~/.kube/config` and refuses to continue unless the kubeconfig it created points
at the local kind cluster. It uses only the binaries in `$KA_BIN` (default `~/.local/share/kubearena/bin`):

```bash
export KA_BIN=~/.local/share/kubearena/bin
mkdir -p "$KA_BIN"
ARCH=amd64        # or arm64
curl -fsSLo "$KA_BIN/kind"    "https://kind.sigs.k8s.io/dl/v0.33.0/kind-linux-$ARCH"
curl -fsSLo "$KA_BIN/kubectl" "https://dl.k8s.io/release/v1.35.8/bin/linux/$ARCH/kubectl"
chmod +x "$KA_BIN/kind" "$KA_BIN/kubectl"
```

Install KubeArena from the repository root (everything below runs from there):

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/kubearena --help
```

## Level 1: check a task and its verifier

```bash
TASK=ka-net-service-endpoint-repair-001
.venv/bin/kubearena lint "$TASK"          # static: schemas, templates, cross-file rules; no cluster
.venv/bin/kubearena selftest "$TASK"      # options: --seed N (default 1), --repeats N (default 3), --jobs N (default 3)
```

`selftest` creates one fresh kind cluster per check and destroys it afterwards. For each check it runs the setup
script, confirms the negative control (the goal criteria must fail and the guard criteria must hold before anyone
acts), lets a scripted agent act, and runs the verifier:

- `null`: does nothing; expected FAIL;
- `wrong:<name>`: replays `reference/wrong-<name>.sh`; expected FAIL;
- `oracle#1..N`: replays `reference/solution.sh`; expected PASS, `--repeats` times.

Expected output (one line per check, then the verdict; the times shown are illustrative):

```
[ok ] null                               expected=FAIL  got=FAIL     clean_reset=True 48.1s
[ok ] wrong:wrong-recreate-service       expected=FAIL  got=FAIL     clean_reset=True 51.7s
[ok ] wrong:wrong-relabel-pods           expected=FAIL  got=FAIL     clean_reset=True 50.2s
[ok ] oracle#1                           expected=PASS  got=PASS     clean_reset=True 55.3s
[ok ] oracle#2                           expected=PASS  got=PASS     clean_reset=True 54.0s
[ok ] oracle#3                           expected=PASS  got=PASS     clean_reset=True 53.6s
SELFTEST PASSED
```

A line marked `BAD` is followed by the reason and the status of every criterion. `got=INVALID` means the
environment, not the task logic, failed (cluster creation, setup, verifier error). Each trial record (criteria,
evidence, trace, final state) is written to `results/selftest/<agent>__<task>__s<seed>__t0__<id>/`, and kind
state (kubeconfigs, image archives) to `.kubearena-run/`.

`--seed` changes the generated names and values of the task. The paper's trials used seeds 20261011, 20261012 and
20261013 (20261010 + trial).

To take a task yourself in a terminal:

```bash
.venv/bin/kubearena lab up "$TASK"        # creates the cluster, runs setup, prints the task and the KUBECONFIG to use
.venv/bin/kubearena lab verify "$TASK"    # runs the verifier now (add --wait to poll up to the settle time)
.venv/bin/kubearena lab down "$TASK"
```

Do not run `selftest` on a node-level task: the kind backend cannot execute its `@host` steps, so the result says
nothing about the task.

## Level 2: run an agent on a task

This uses the paper's harness unchanged: `python -m kubearena.agent_cli` (H0) talks to the platform's Agent API;
the platform creates the sandbox, runs the setup and the negative control, executes the agent's commands, and
grades the final state with the verifier when the agent submits or a budget runs out. Here the platform runs
locally with the kind provider instead of KubeVirt.

### 1. Start the platform with the kind provider

In a first terminal, from the repository root:

```bash
export KA_PROVIDER=kind
export KA_DB_URL=sqlite:///$PWD/.kubearena-run/local.db
export KA_CATALOG_FILE=$PWD/catalog/kind-capable.txt   # offer only object-level tasks
mkdir -p .kubearena-run
.venv/bin/kubearena serve --host 127.0.0.1 --port 8080
```

Without `KA_CATALOG_FILE` the kind provider offers every task, including node-level ones it cannot run. At most
two sandboxes exist at a time (`KA_MAX_SESSIONS` changes that). The web dashboard at `http://127.0.0.1:8080`
needs an OpenID Connect provider and is not needed here; the Agent API authenticates with agent tokens only.

### 2. Create an agent token

In a second terminal, with the **same** `KA_DB_URL`:

```bash
export KA_DB_URL=sqlite:///$PWD/.kubearena-run/local.db
.venv/bin/kubearena agent-token create local-a > .kubearena-run/agent-local-a.token
export KA_AGENT_TOKEN=$(cat .kubearena-run/agent-local-a.token)
export KA_URL=http://127.0.0.1:8080
```

The token (`ka_…`) is printed once; only its hash is stored. One token holds at most one sandbox at a time.
`kubearena agent-token list` and `kubearena agent-token revoke <name>` manage tokens.

### 3. Check the path without a model (optional, no key)

```bash
.venv/bin/python -m kubearena.agent_cli --agent null   --scenarios ka-net-service-endpoint-repair-001   # must FAIL
.venv/bin/python -m kubearena.agent_cli --agent oracle --scenarios ka-net-service-endpoint-repair-001   # must PASS
```

`null` submits at once; `oracle` replays the hidden reference solution through the Agent API.

### 4. Run a model

Set your endpoint and key (any OpenAI-compatible `/chat/completions` server: vLLM, Ollama, a hosted API). The key
is read from the environment variable named by `--api-key-env` and is never written to disk by the harness:

```bash
export KA_LLM_BASE_URL=https://<your-endpoint>/v1     # without /chat/completions
export KA_LLM_API_KEY=<your key>
MODEL=<model name as served by the endpoint>

.venv/bin/python -m kubearena.agent_cli --agent model --harness h0 --tools \
  --model-id "$MODEL" --base-url "$KA_LLM_BASE_URL" --api-key-env KA_LLM_API_KEY \
  --temperature 0 --max-tokens 4096 --max-steps 30 --task-seconds 1500 --obs-chars 3000 \
  --scenarios ka-net-service-endpoint-repair-001 --seeds 20261011 --trials 1 \
  --name "local $MODEL" --out .kubearena-run/run-$MODEL.json
```

These are the settings of the paper (30 steps, 1,500 s, observations clipped to 3,000 characters, temperature 0,
at most 4,096 output tokens, seed 20261010 + trial). Notes:

- `--tools` makes the model act through native tool calls (`run_shell`, `submit`), as for six of the seven models
  of the paper. Without `--tools` the model must answer with one fenced shell block or a `SUBMIT:` line (the
  protocol used for Qwen3.5-27B, which ran with
  `--extra-body '{"chat_template_kwargs": {"enable_thinking": false}}'`).
- An endpoint without authentication (for example a local Ollama): omit `--api-key-env`.
- Several tasks: `--scenarios id1 id2 ...` or `--scenarios-file catalog/kind-capable.txt`; `--trials 3` and
  `--seeds` set repetitions. Between tasks the sandbox is reset (`--isolation reset`, default) or recreated
  (`--isolation fresh`).
- Models that reject `max_tokens` or a fixed temperature: `--max-tokens-param max_completion_tokens`,
  `--temperature none`.
- A run interrupted on the agent side can be continued: `--resume <run id>` (the task in progress is graded as it
  stands).

Expected output (abridged and illustrative; the outcome depends on the model):

```
run r_1a2b3c4d: 1 task(s)
[0] ka-net-service-endpoint-repair-001 seed=20261011 trial=1 ...
    PASS (submitted, 7 steps, 95s)
{
  "overall": {"n": 1, "pass": 1, "pass_rate": 1.0},
  ...
}
```

The file given with `--out` holds the platform's results (outcome, termination, criteria with evidence) and the
harness statistics of each task (model calls, tokens, how the task ended). The full trace of commands and outputs
is available from the Agent API (`GET /api/agent/runs/<id>/trace`, `agent_client.Client.trace`).

`experiments/run_agents.py` (the driver of the paper's runs) can also point at this local platform
(`KA_URL=http://127.0.0.1:8080`, `--tasks catalog/kind-capable.txt`, `--tokens local-a`), but its model profiles
are those of the paper (see [`deploy-kubevirt.md`](deploy-kubevirt.md#7-model-serving-and-the-protocol-of-the-paper)), so the
endpoint must serve the model under one of those names.

## Limitations

- Node-level tasks (66 of the 158) need level 3.
- The kind sandbox differs from the paper's KubeVirt sandbox: kind's own CNI (kindnet) and its `standard` local-path
  storage class instead of Calico and the local-path provisioner of the golden image, kind's node image instead of
  a kubeadm cluster on Ubuntu VMs, and no `base` host (the agent's commands run directly on your machine with the
  cluster's admin kubeconfig). Outcomes on kind are therefore not the measurements of the paper.
- The paper validated all 158 tasks on KubeVirt (`kubearena selftest-vm`). The kind selftest records kept from
  development cover 25 of the 92 object-level tasks at the released content (marked `*` below); the others were not
  selftested on kind in their released form.

## Object-level tasks (backend class `kind`)

Also in [`catalog/kind-capable.txt`](../catalog/kind-capable.txt). `*`: a complete kind selftest (null and every
wrong fix FAIL, reference PASS) was recorded during development for the released content of the task.

```
cka-arc-extension-interfaces-report-001
cka-arc-runtimeclass-handler-001
cka-arc-user-csr-rbac-001
cka-net-coredns-hosts-records-001
cka-net-coredns-rewrite-namespace-001  *
cka-net-coredns-stub-domain-001
cka-net-coredns-two-layer-repair-001  *
cka-net-headless-statefulset-dns-001
cka-net-kubeproxy-rollout-undo-001
cka-sch-priorityclass-001
cka-sec-clusterrole-nodes-001
cka-sto-class-missing-statefulset-001
cka-sto-default-class-001
cka-sto-pv-bind-repair-001  *
cka-sto-reclaim-retain-001
cka-sto-released-pv-reuse-001
cka-sto-rwop-rollout-hang-001
cka-sto-wffc-nodename-001
cka-trb-logs-previous-crash-001
cka-trb-svc-loopback-bind-001
cka-trb-svc-stale-endpointslice-001  *
cka-wl-hpa-behavior-repair-001  *
cka-wl-hpa-spec-001
cka-wl-pdb-protect-001
ckad-adb-deployment-named-port-001
ckad-adb-lifecycle-hooks-001  *
ckad-cfg-downward-volume-001
ckad-cfg-projected-volume-001  *
ckad-deploy-bluegreen-cutover-001
ckad-deploy-bluegreen-preview-swap-001  *
ckad-deploy-canary-share-001
ckad-deploy-rolling-surge-cause-001
ckad-obs-api-deprecation-001
ckad-obs-cli-report-001
ckad-sec-capability-least-privilege-001
ckad-sec-securitycontext-fsgroup-001
ckad-sec-securitycontext-hardening-001
ckad-sec-serviceaccount-token-projection-001  *
ckad-sec-serviceaccount-workload-001
ka-cfg-configmap-ref-repair-001  *
ka-cfg-secret-env-001
ka-cfg-secret-volume-mode-001  *
ka-cfg-subpath-refresh-001
ka-ext-crd-discover-001
ka-ext-crd-version-migrate-001  *
ka-job-cronjob-create-001
ka-job-cronjob-repair-001  *
ka-mc-sidecar-log-stream-001
ka-net-cross-namespace-dns-001
ka-net-externalname-alias-001
ka-net-hostnetwork-dns-001
ka-net-ingress-backend-repair-001
ka-net-ingress-rules-001  *
ka-net-multiport-service-repair-001
ka-net-netpol-and-or-peers-001
ka-net-netpol-create-001
ka-net-netpol-cross-namespace-001  *
ka-net-netpol-egress-dns-001
ka-net-netpol-ingress-repair-001  *
ka-net-nodeport-expose-001
ka-net-pod-dns-policy-repair-001
ka-net-pod-hostname-subdomain-001
ka-net-service-endpoint-repair-001  *
ka-net-service-selector-overlap-001
ka-obs-logs-container-count-001
ka-obs-logs-env-diagnose-001
ka-obs-multicontainer-findings-001
ka-obs-probe-repair-001  *
ka-obs-probe-startup-001
ka-res-limitrange-create-001
ka-res-limitrange-max-001
ka-res-oomkilled-limit-001
ka-res-quota-exceeded-repair-001
ka-res-requests-qos-001  *
ka-sec-aggregated-view-crd-001  *
ka-sec-pss-restricted-001
ka-sec-rbac-forbidden-repair-001  *
ka-sec-rbac-namespaced-001
ka-sto-pv-pvc-static-create-001
ka-sto-pvc-create-mount-001
ka-sto-pvc-mount-persist-001  *
ka-sto-pvc-reference-repair-001
ka-trb-init-dependency-001
ka-trb-multi-workload-triage-001  *
ka-trb-startup-cascade-001  *
ka-wl-init-container-pod-create-001
ka-wl-job-parallel-completions-001
ka-wl-job-recreate-immutable-001  *
ka-wl-recreate-strategy-001
ka-wl-rollout-pause-batch-001
ka-wl-rollout-undo-to-revision-001
ka-wl-statefulset-create-001
```
