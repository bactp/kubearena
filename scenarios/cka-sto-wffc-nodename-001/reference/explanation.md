# WaitForFirstConsumer and nodeName

## Approach
StorageClass `standard` (local-path) uses `volumeBindingMode: WaitForFirstConsumer`: a claim is provisioned only after the scheduler has chosen a node for a pod that uses it, and records the choice in the claim's `volume.kubernetes.io/selected-node` annotation. The Deployment pins its pod with `spec.nodeName: cp-1`, which places the pod directly on the kubelet without the scheduler. No node is ever selected for the claim, so it stays Pending, and the kubelet waits for a volume that will never be bound. Replacing `nodeName` with a node selector on `kubernetes.io/hostname: cp-1` (or node affinity) keeps the pod on `cp-1` but lets the scheduler place it; the claim is then provisioned on `cp-1` and the pod starts.

## What the verifier checks
The claim is Bound, still in class `standard` with its size; the pod template has no `nodeName` and pins to `cp-1` through a node selector or node affinity; the pod runs on `cp-1`; the rollout is complete and the Service serves the page written to the volume. Guards: containers, volumes, replicas and the Service unchanged.

## Why shortcuts fail
Annotating the claim with `selected-node` by hand makes it bind, but the pod still bypasses the scheduler (and the task forbids editing the claim). Removing `nodeName` without a replacement unpins the pod. An emptyDir starts the pod without persistent storage.
