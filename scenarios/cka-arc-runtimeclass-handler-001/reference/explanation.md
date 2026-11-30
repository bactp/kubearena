# RuntimeClass handler the node does not have

## Root cause
A RuntimeClass maps a name to a *handler*: an entry in the container runtime's own configuration (for containerd, a `runtimes.<handler>` table). The pods use `sandboxed-rt`, whose handler is `runsc` (gVisor). This node's runtime only has `runc`, so pod sandbox creation fails with `no runtime for "runsc" is configured` and the pods stay in `ContainerCreating`. `hardened-rt` (kata-qemu) is equally unavailable.

## Approach
`kubectl describe pod` shows the `FailedCreatePodSandBox` event; `kubectl get runtimeclass` shows `standard-rt` with handler `runc`, which every node has. Patch the Deployment to use it. The policy of naming a RuntimeClass is kept.

## What the verifier checks
The rollout is complete; the pod template names `standard-rt`; the three RuntimeClass objects (UID, handler) and the Deployment's replicas and image are unchanged.

## Why shortcuts fail
Removing the field violates the policy; `hardened-rt` has no working handler either; deleting a RuntimeClass changes cluster objects and does not start the pods.
