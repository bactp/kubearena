# Management cluster bootstrap

The configuration of the management cluster (the host cluster of the KubeArena platform) used for the paper,
exported from the live cluster on 2026-10-14. Nothing here is secret. The step-by-step guide is
[`docs/deploy-kubevirt.md`](../../docs/deploy-kubevirt.md).

| Part | Version | Source |
|---|---|---|
| Kubernetes (kubeadm, 1 control plane + 2 workers) | v1.35.9, containerd 2.2.1, Ubuntu 22.04 | `node-bootstrap.sh`, `kubeadm-config.yaml` |
| CNI: Cilium (Helm) | 1.20.2 | `cilium-values.yaml` |
| Storage: Longhorn (Helm) | 1.13.0 | `longhorn-values.yaml`, `storageclass-longhorn-1r.yaml` (1 replica, used by the platform and golden PVCs); `longhorn` stays the default class |
| KubeVirt (operator) | v1.9.0 | `kubevirt-cr.yaml` |
| CDI (operator) | v1.66.1 | `cdi-cr.yaml` (feature gate `HonorWaitForFirstConsumer`) |
| metrics-server (Helm chart) | 3.14.0 | `metrics-server-values.yaml` |

Install order: nodes (`node-bootstrap.sh` on every node) -> `kubeadm init` with `kubeadm-config.yaml` (your
control-plane address in `certSANs`) and `kubeadm join` of the workers -> Cilium -> Longhorn -> storage class
`longhorn-1r` -> KubeVirt operator, then CR -> CDI operator, then CR -> golden image on every worker
(`scripts/golden/`) -> metrics-server -> platform image (`scripts/build-image.sh`) -> `scripts/deploy.sh`.
KVM must be usable inside the worker machines (`/dev/kvm`; nested virtualisation if the workers are VMs).

containerd is pinned to 2.2.1 on purpose: containerd 2.3 and later deleted the golden containerDisk image right
after `ctr images import` on this cluster.
