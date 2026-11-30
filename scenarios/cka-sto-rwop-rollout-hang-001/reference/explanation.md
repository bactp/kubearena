# ReadWriteOncePod and a surging rolling update

## Root cause
The claim uses the `ReadWriteOncePod` access mode: only one pod in the whole cluster may use it (unlike `ReadWriteOnce`, which allows several pods on one node). The Deployment has 1 replica and the default RollingUpdate strategy (maxSurge 25% rounds up to 1, maxUnavailable 25% rounds down to 0). On an update the controller first starts a second pod and waits for it to be ready before stopping the old one, but the scheduler refuses the second pod (`node has pod using PersistentVolumeClaim with the same name and ReadWriteOncePod access mode`). The update waits forever.

## Approach
Switch the Deployment to `strategy: Recreate` (or RollingUpdate with `maxSurge: 0`, `maxUnavailable: 1`). The strategy is not part of the pod template, so this does not create a new revision; the controller now scales the old ReplicaSet to 0 first, the claim is released, and the Pending pod is scheduled and starts with the same volume.

## What the verifier checks
- The rollout is complete and `/release.txt` returns `{{v2}}` through the Service.
- The strategy is `Recreate` or has `maxSurge: 0`.
- Guards: the claim keeps its UID, volume and `ReadWriteOncePod`, and `/index.html` still returns the journal line written by the first release; the pod template still has `RELEASE={{v2}}`; replicas, container, mounts, volumes and the Service are unchanged.

## Why shortcuts fail
- Scaling to 0 and back finishes this update but leaves the surging strategy for the next one.
- Rolling back serves the old release.
- A new `ReadWriteOnce` claim (accessModes cannot be changed in place) loses the journal and the guarantee.
