# Node labels set by the kubelet

## Approach
Pods that select `tier=web` stay Pending while the node carries `tier=batch`. That value came from `--node-labels` in `/var/lib/kubelet/kubeadm-flags.env` (read through the unit's `EnvironmentFile`), which the kubelet applies when the node registers; it does not rewrite the labels of an existing Node object afterwards. So there are two things to correct: the flag on the node (so a re-registered node gets the right label) and the label on the Node object (so the pods are scheduled now): `kubectl label node w-1 tier=web --overwrite`.

## What the verifier checks
The flag says `tier=web` and no `tier=batch` remains, the Node carries `tier=web`, the kubelet is active, the Deployment is rolled out. Guards: the Deployment spec is unchanged, the kubelet flags file keeps its variable.

## Why shortcuts fail
`kubectl label --overwrite` alone makes the pods run but leaves the flag at `tier=batch`, which is the wrong source for any re-registration. Correcting only the flag and restarting the kubelet leaves the existing Node object labelled `batch`. Editing the Deployment's selector to `batch` changes what the workload asked for.
