# Controller manager that has a controller switched off

## Approach
The Deployment controller creates a ReplicaSet, and the ReplicaSet controller creates the pods; both run inside `kube-controller-manager`. A ReplicaSet without pods and without error events therefore points at that process, and since it does not crash, the cause is its configuration. Its static pod manifest on `cp-1` carries `--controllers=*,-replicaset`, which starts every controller except the ReplicaSet one. Removing the line (the default is `*`) and letting the kubelet restart the pod fixes it.

## What the verifier checks
The manifest no longer disables the replicaset controller, the container is Ready and the Deployment reports two ready replicas (queried on `cp-1` with `admin.conf`). Guards: the other flags of the manifest are intact, and the pods are owned by a ReplicaSet while the Deployment still has two replicas.

## Why shortcuts fail
Bare pods with the same label leave the Deployment broken, and are caught by the ownership guard. Disabling a different controller instead does not bring the ReplicaSet one back. Removing the manifest takes the whole controller manager away.
