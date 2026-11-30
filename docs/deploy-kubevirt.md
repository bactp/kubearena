# Rebuilding the full testbed (level 3)

This guide rebuilds the environment of the paper: a kubeadm management cluster with KubeVirt, the golden VM
image that every sandbox boots from, the KubeArena platform with its bundled Keycloak, agent tokens, and the run
protocol of the paper with `experiments/run_agents.py`. Every reported run of the paper used this setup: harness
H0 (`kubearena.agent_cli`) against the platform's Agent API, with every task in a KubeVirt sandbox.

> **Status of this guide.** It is documentation only. It was assembled from the deployment files and scripts of
> this repository (`deploy/`, `scripts/`), the platform code, and the development records of the paper's runs. It
> was **not re-executed end to end for this artifact**. Commands marked *upstream* are the usual installation
> commands of third-party projects at the versions pinned here; they are not part of this repository's scripts.
> The scripts run `kubectl`, `ssh` and `sudo` on the machines you point them at: read each one before running it,
> and never run them against a cluster you do not own.

Order of the steps:

1. machines → 2. management cluster → 3. golden image → 4. platform image → 5. platform and Keycloak →
6. validation and agent tokens → 7. model serving and the protocol of the paper.

## 1. Hardware

**Used for the paper.** The management cluster ran on three OpenStack virtual machines with nested KVM:

| Role | vCPU | Memory | Disk |
|---|---|---|---|
| control plane | 4 | 8 GiB | 80 GB |
| worker (x2) | 12 | 32 GiB | 200 GB |

(This is the cluster as rebuilt on 2026-10-14, before the runs of the paper; later changes, if any, are not
recorded in this repository.) The models were served on a separate GPU cluster by vLLM 0.31.0 on NVIDIA RTX PRO
6000 Blackwell (96 GB) GPUs, behind an OpenAI-compatible gateway.

**Required.**

- Workers with hardware virtualisation usable from Kubernetes (`/dev/kvm` on every worker; nested virtualisation
  enabled if the workers are themselves VMs). `deploy/cluster/node-bootstrap.sh` prints `kvm yes|NO` at the end.
- Memory decides how many sandboxes run at once. Each sandbox VM gets (from `src/kubearena/providers/kubevirt.py`,
  plus about 300 MiB of overhead per VM):

  | Topology | VMs | Memory |
  |---|---|---|
  | single node (most tasks) | `base` 1 vCPU / 1 GiB, `cp-1` 2 vCPU / 3 GiB | about 4.6 GiB |
  | with N workers | plus `w-1..N`, 2 vCPU / 2 GiB each | plus about 2.3 GiB per worker |
  | three control planes (2 tasks) | `base`, `cp-1..3` at 2 vCPU / 2 GiB each | about 10 GiB in practice |

  The platform admits a new sandbox only if the workers have free memory for it (or up to `KA_MAX_SESSIONS`), and
  otherwise answers `capacity_exceeded`, which the harness waits out. One agent token holds one sandbox at a time.
- Outbound internet for the nodes during installation and the golden-image build. Sandboxes have no internet.
- A workstation with `kubectl`, `helm`, `docker`, `python3` and ssh access to the nodes.
- An OpenAI-compatible endpoint for the models (section 7).

## 2. Management cluster

Versions (the files in `deploy/cluster/` are exported from the paper's cluster):

| Component | Version | File |
|---|---|---|
| Ubuntu | 22.04 | |
| Kubernetes (kubeadm, kubelet, kubectl) | 1.35.9 | `node-bootstrap.sh`, `kubeadm-config.yaml` |
| containerd | 2.2.1 (pinned: 2.3+ deleted the golden containerDisk image after import) | `node-bootstrap.sh` |
| Cilium (Helm) | 1.20.2 | `cilium-values.yaml` |
| Longhorn (Helm) | 1.13.0 | `longhorn-values.yaml`, `storageclass-longhorn-1r.yaml` |
| KubeVirt | v1.9.0 | `kubevirt-cr.yaml` |
| CDI (only used to build the golden image) | v1.66.1 | `cdi-cr.yaml` |
| metrics-server (Helm chart) | 3.14.0 | `metrics-server-values.yaml` |
| Keycloak | 26.8.0 (`quay.io/keycloak/keycloak:26.8.0`) | `scripts/deploy.sh` |

Steps:

```bash
# 2.1 every node (as root); versions can be overridden with K8S_MINOR, K8S_VER, CONTAINERD_VER
ssh ubuntu@<node> sudo bash -s < deploy/cluster/node-bootstrap.sh

# 2.2 control plane: put its address into certSANs, then
sed -i 's/__CONTROL_PLANE_ADDRESS__/<control-plane-ip>/' deploy/cluster/kubeadm-config.yaml
sudo kubeadm init --config deploy/cluster/kubeadm-config.yaml      # pod CIDR 10.244.0.0/16, services 10.96.0.0/12
#     on each worker: the `kubeadm join ...` command that kubeadm init prints

# 2.3 CNI, storage, virtualisation (upstream install commands)
helm repo add cilium https://helm.cilium.io/
helm install cilium cilium/cilium --version 1.20.2 -n kube-system -f deploy/cluster/cilium-values.yaml
helm repo add longhorn https://charts.longhorn.io
helm install longhorn longhorn/longhorn --version 1.13.0 -n longhorn-system --create-namespace \
  -f deploy/cluster/longhorn-values.yaml
kubectl apply -f deploy/cluster/storageclass-longhorn-1r.yaml
kubectl apply -f https://github.com/kubevirt/kubevirt/releases/download/v1.9.0/kubevirt-operator.yaml
kubectl apply -f deploy/cluster/kubevirt-cr.yaml
kubectl apply -f https://github.com/kubevirt/containerized-data-importer/releases/download/v1.66.1/cdi-operator.yaml
kubectl apply -f deploy/cluster/cdi-cr.yaml
helm repo add metrics-server https://kubernetes-sigs.github.io/metrics-server/
helm upgrade --install metrics-server metrics-server/metrics-server --version 3.14.0 -n kube-system \
  -f deploy/cluster/metrics-server-values.yaml
```

Cilium must enforce NetworkPolicy (it does by default): every sandbox namespace gets default-deny policies, and
the sandboxes rely on them for isolation from each other, from the management cluster and from the internet.
Inside the sandboxes, Calico runs in VXLAN mode because Cilium drops IP-in-IP.

## 3. Golden image

Every sandbox VM boots from one read-only containerDisk image, `localhost/kubearena/node-golden:v5` (the default
of `KA_GOLDEN_IMAGE`). It is an Ubuntu 22.04 cloud image with containerd, kubeadm/kubelet/kubectl 1.35, preloaded
kubeadm and Calico images, the local-path provisioner (as storage class `standard`), the images the tasks use
(busybox 1.36.1, agnhost 2.53, registry 2.8.3, alpine 3.22), the tools a candidate expects (vim, jq, yq, helm 3,
etcdctl/etcdutl 3.6, crictl, podman, buildah, haproxy), add-on manifests in `/opt/addons` (Gateway API v1.6.2
CRDs, Traefik chart 41.6.1, metrics-server v0.9.0), and an offline package mirror for a kubeadm upgrade to 1.36.
Because sandboxes have no internet, everything a task needs is in this image.

The pipeline is in `scripts/golden/`:

```bash
# 3.1 on a cluster node (it must reach VM pod IPs), with kubectl for the management cluster:
#     imports the Ubuntu cloud image with CDI (first time), boots a builder VM, runs provision-node.sh in it,
#     and leaves the disk as PVC golden/node-golden-v5
VERSION=v5 scripts/golden/build-golden-disk.sh

# 3.2 on a cluster node: converts the PVC to a compressed qcow2 under /var/tmp/kubearena-golden/ on worker NODE
VERSION=v5 NODE=<worker-node-name> scripts/golden/convert-golden.sh

# 3.3 on the workstation: wraps the qcow2 as an OCI image (oci_from_qcow2.py) and imports it into containerd on
#     every worker with `ctr -n k8s.io images import` (no registry)
KEY=~/.ssh/<worker-key> WORKERS="<worker-1-ip> <worker-2-ip>" SRC_HOST=<ip of NODE> VERSION=v5 \
  scripts/golden/publish-golden.sh
```

Pinning. `provision-node.sh` pins most versions by variable (`K8S_MINOR`, `YQ_VERSION`, `LOCAL_PATH_VERSION`,
`CRICTL_VERSION`, `GATEWAY_API_VERSION`, `TRAEFIK_CHART`, `METRICS_SERVER_VERSION`, `REGISTRY_IMAGE`,
`UPGRADE_MINOR`), but it resolves the latest release at build time for Calico (`CALICO_VERSION`), Helm 3
(`HELM_VERSION`), etcd 3.6 (`ETCD_VERSION`) and the 1.35 patch release of kubeadm. The development notes record
kubeadm 1.35.9 and Calico v3.33.0 for the first golden build; the exact Calico, Helm and etcd versions inside the
v5 image used for the paper were not recorded. Set these variables (for example `CALICO_VERSION=v3.33.0`) to make a
rebuild repeatable. A different image can change the outcome of tasks that depend on tool versions.

## 4. Platform image

```bash
# builds the image from this repository with docker and imports it into containerd on every worker
KEY=~/.ssh/<worker-key> WORKERS="<worker-1-ip> <worker-2-ip>" scripts/build-image.sh
```

The image (`localhost/kubearena/platform:0.1.0`, see `Dockerfile`) holds the platform, the 158 tasks, the catalogue
and the web dashboard, and kubectl 1.35.9 and ssh for the KubeVirt provider. With a registry instead, build and
push it yourself and pass `IMAGE=<your-registry>/kubearena/platform:0.1.0` to `deploy.sh`.

## 5. Platform and Keycloak

```bash
KUBECONFIG=<management-cluster-kubeconfig> NODE_IP=<node-ip> ADMIN_USERS=<your-username> scripts/deploy.sh
```

Optional variables: `PUBLIC_URL` and `AUTH_URL` (default `http://$NODE_IP:30800` and `:30880`), `IMAGE`,
`GOLDEN_IMAGE`, `KEYCLOAK_IMAGE`, `MAX_SESSIONS`, `KA_SECRETS_DIR` (default `~/.kubearena/secrets`). The script:

- creates the namespaces `kubearena` (platform) and `kubearena-auth` (Keycloak) and the platform's RBAC
  (`deploy/k8s/00-namespaces.yaml`, `10-rbac.yaml`; a cluster role limited to namespaces, VMs and NetworkPolicies);
- generates the session secret, the client secret of the Keycloak admin-API client and the Keycloak admin
  password (stored in `$KA_SECRETS_DIR/keycloak-admin.password`); nothing secret is in the repository;
- renders `deploy/kubearena-realm.json` (realm `kubearena`, public client `kubearena-web` with PKCE, redirect URIs
  from `PUBLIC_URL`) and the manifests into `deploy/out/`. **`deploy/out/30-keycloak.yaml` then contains the
  generated client secret: do not commit or publish `deploy/out/`;**
- deploys Keycloak (dev mode, H2 database on a 1 GiB Longhorn volume, NodePort 30880) with the login theme in
  `deploy/keycloak-theme/` and applies the realm settings (`scripts/keycloak-branding.sh`);
- publishes `catalog/available.txt` (the 158 tasks), `catalog/reset-api.txt` and `catalog/exam-excluded.txt` as the
  ConfigMap `kubearena-catalog` and deploys the platform (`deploy/k8s/20-platform.yaml`, NodePort 30800,
  SQLite on a 1 GiB Longhorn volume, one idle single-node sandbox kept warm with `KA_WARM_POOL_SIZE=1`).

Keycloak is only needed for people using the web dashboard (accounts: register on the login page or use
`scripts/create-user.sh <username>`). Agents do not use it: the Agent API authenticates with agent tokens.

`catalog/reset-api.txt` matters for the protocol: between two tasks of a run, a task listed there is reset through
the Kubernetes API (the cluster returns to a recorded baseline digest); every other task gets a recreated sandbox.

## 6. Validation and agent tokens

**Validate the tasks on your sandboxes** (the same proof as level 1, on KubeVirt: the negative control holds, the
null agent and every wrong fix FAIL, the reference solution PASSes twice, and the API reset returns to the baseline):

```bash
KUBECONFIG=<kubeconfig> SHARDS=2 WORKERS=0 RUN=r1 scripts/selftest-vm.sh   # parallel Jobs in namespace kubearena
kubectl -n kubearena wait --for=condition=complete --timeout=8h job -l app=kubearena-selftest
RUN=r1 scripts/collect-selftest-vm.sh        # merges the passing ids into catalog/available.txt and reset-api.txt
```

Run `WORKERS=1`, `2` and `3` for the tasks with workers. `selftest-vm.sh` does not select the two tasks with
three control planes; run them with `scripts/selftest-vm-one.sh --control-planes 3 <task-id> ...` (it uses the
long-lived pod of `deploy/k8s/45-selftest-runner.yaml`). Note that `collect-selftest-vm.sh` rewrites the catalogue
files; the shipped files list what passed on the paper's cluster.

`scripts/e2e-platform.py` checks the browser path of a deployment (Keycloak login, terminal, check, reset);
it needs `PLATFORM`, `AUTH` and `KC_ADMIN_PASSWORD` and creates and deletes a throwaway user.

**Create agent tokens.** One token is one agent identity and holds one sandbox at a time; `run_agents.py` uses two per
model (`bench-<model>-a` and `-b` unless `--tokens` is given). Create them inside the platform pod (the token is
printed once and stored only as a hash) and keep each in a file `agent-<name>.token`:

```bash
export KA_TOKEN_DIR=~/.kubearena/tokens; mkdir -p "$KA_TOKEN_DIR"; chmod 700 "$KA_TOKEN_DIR"
for t in bench-gpt-oss-20b-a bench-gpt-oss-20b-b; do
  kubectl -n kubearena exec deploy/kubearena-platform -- kubearena agent-token create "$t" > "$KA_TOKEN_DIR/agent-$t.token"
done
# list / revoke:  kubectl -n kubearena exec deploy/kubearena-platform -- kubearena agent-token list
```

An admin of the web dashboard can do the same through `POST /api/admin/agents {"name": ...}`.

**Readiness check** before any model run, with the settings of the real run (null must FAIL every task, oracle must
PASS every task; this proves the sandbox, the command path and the grading):

```bash
export KA_URL=http://<node-ip>:30800 KA_AGENT_TOKEN=$(cat "$KA_TOKEN_DIR/agent-bench-gpt-oss-20b-a.token")
T="ka-net-service-endpoint-repair-001 cka-arc-etcd-restore-001"      # one object-level, one node-level task
python -m kubearena.agent_cli --agent null   --scenarios $T --max-steps 30 --task-seconds 1500   # must FAIL
python -m kubearena.agent_cli --agent oracle --scenarios $T --max-steps 30 --task-seconds 1500   # must PASS
```

With the default `--isolation reset` one sandbox is reused, so a run can only hold tasks of the same topology;
tasks with workers or three control planes need `--isolation fresh` (as `run_agents.py` does).

## 7. Model serving and the protocol of the paper

### Model endpoint

`run_agents.py` and `agent_cli` call any OpenAI-compatible `/chat/completions` endpoint. For the paper:

| Model (served name) | Parameters | Context | Precision | Reply format |
|---|---|---|---|---|
| `gpt-oss-20b` | 21B, 3.6B active | 65,536 | MXFP4 | native tool calls |
| `gpt-oss-120b` | 117B, 5.1B active | 131,072 | MXFP4 | native tool calls |
| `qwen3.5-27b` | 27B dense | 131,072 | FP8 | fenced shell block, thinking off |
| `qwen2.5-72b` | 72B dense | 131,072 | FP8 | native tool calls |
| `llama-3.3-70b` | 70B dense | 131,072 | FP8 | native tool calls |
| `mistral-small-3.2` | 24B dense | 131,072 | BF16 | native tool calls |
| `gemma-4-31b` | 31B dense | 65,536 | BF16 | native tool calls |

Requirements on the endpoint: the served model names are the ones in the first column (they are sent as the
`model` field; otherwise add a profile to `PROFILES` in `run_agents.py` with the same protocol settings); tool calling is
enabled for the models that use native tool calls; Qwen3.5-27B accepts
`chat_template_kwargs: {"enable_thinking": false}`; the endpoint is reachable from the machine that runs `run_agents.py`
(the sandboxes never call the model). Set the endpoint in the environment (see `.env.example`):

```bash
export KA_URL=http://<node-ip>:30800
export KA_TOKEN_DIR=~/.kubearena/tokens
export KA_LLM_BASE_URL=https://<your-llm-gateway>/v1
export KA_LLM_API_KEY=<key>
# export SSL_CERT_FILE=<ca-bundle>   when the gateway uses a private certificate authority
```

### Protocol

Fixed by `run_agents.py` for every model: harness H0 (system prompt `api-p1`, or `api-p1-tools` with native tool calls),
at most 30 commands and 1,500 s per task, each output stream clipped to 3,000 characters for the model (the
platform trace keeps up to about 12,000), temperature 0, at most 4,096 output tokens, no intermediate verifier
checks, three trials with seed 20261010 + t (so trial t of every model sees the same task instance). Single-node
tasks of a token share one sandbox, reset between tasks; tasks with workers or three control planes get a fresh
sandbox each, and the three-control-plane tasks run one at a time across all models (file lock `.ha.lock`).

```bash
M=gpt-oss-20b
python experiments/run_agents.py split  --model $M --tasks scenarios/tasks-158.txt   # writes and prints the split only
python experiments/run_agents.py run    --model $M --tasks scenarios/tasks-158.txt   # trials 1, 2, 3 (--trials to choose)
python experiments/run_agents.py status --model $M
python experiments/run_agents.py redo   --model $M      # only if items were still lost to harness/platform errors
```

`run` works trial by trial; within a trial the tokens run in parallel. After each trial it re-runs, up to two
rounds (`--redo-rounds`), the items ended by the harness or the platform rather than by the model (endpoint
errors, platform errors, a restarted runner) and the items graded INVALID; a task the model ended (by submitting
or by exhausting its budget) is never re-run. The merge keeps
the latest attempt and records the replaced one. If the endpoint fails three times in a row, `agent_cli` stops and
`run_agents.py` retries the part with backoff. Running `run` again resumes: finished runs are skipped, open ones continued.
Different models use different tokens and can run at the same time, as far as the cluster's memory allows.

### Output and how it maps to the released data

```
runs/agents/<model>/
  split.json                 tokens, isolation and task ids of each part; the protocol arguments; agent code digest
  t<trial>-<part>.json       agent_cli results of one run: per task the outcome, termination, criteria with evidence,
                             and the harness statistics (model calls, tokens, how the task ended)
  t<trial>.json              merge of all parts of a trial (complete: true once every part is done)
  traces/t<trial>-<part>.json.gz   platform trace: every command, output, check and the final grade
  logs/t<trial>-<part>.log   agent_cli output
```

The paper's released runs are in `results/runs/<model>/` with the same layout, and the analysis reads the merged
`t1.json`, `t2.json`, `t3.json` and the traces from there (see `analysis/README.md`). To analyse a rerun with the
same scripts, put its `<model>/` directories in place of the released ones (or point `--root` there). Differences
of the paper's runs from a fresh run of `scenarios/tasks-158.txt`:

- they were made on the 162 tasks of the corpus freeze; the paper analyses 158 of them (the four excluded tasks
  are not in `scenarios/`);
- the first two models (Qwen3.5-27B, gpt-oss-20b) ran on the pre-freeze task list, and the tasks that changed at
  the freeze were re-run for them as a separate sub-run (`--tag delta`, directory `<model>/delta/`), merged by the
  analysis;
- a verifier fix (the reading of `kubectl auth can-i` denials with a reason) was deployed during the first two
  models' runs; items graded before it are regraded by the analysis. The `src/` shipped here contains the fix;
- the agent code was pinned with `--agent-ref` to a development commit (digest `af544fb024606ee5` in every
  `split.json`). The shipped H0 loop is the same; see `experiments/README.md`.

### Further conditions of the paper

The control and plan trials (D° and D+π, started from the seeded instance of trial 1 for the tasks failed in
trial 1), the checklist termination gate, and the knowledge probes (K) use the same platform, tokens and endpoint
through the scripts in `experiments/knowledge/`; they are not covered by this guide.

## Troubleshooting

- `KA_KEEP_FAILED=1` in the ConfigMap `kubearena-platform` keeps a sandbox whose provisioning failed. Enter it from
  the platform pod: `kubectl -n kubearena exec deploy/kubearena-platform -- ssh -i /var/run/kubearena/<ns>/platform.key ubuntu@<vm-ip>`.
- Sandboxes are namespaces `ka-s-<id>` labelled `kubearena.cnlab/managed=true`; selftest sandboxes also carry
  `kubearena.cnlab/exempt=true` and are not removed by the sweeper (delete them by hand after an aborted
  validation: `kubectl delete ns -l kubearena.cnlab/exempt=true`).
- `GET /api/admin/capacity` (admin session) shows the free sandbox slots and the warm pool.
