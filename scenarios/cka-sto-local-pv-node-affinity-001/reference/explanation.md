# Local volume pinned to a node that does not exist

## Approach
A `local` PersistentVolume is a directory on one node, and its required `nodeAffinity` tells the scheduler which node that is. Here it names `{{badnode}}`, a host name no node has, while the data is on `w-1`. The claim is not bound to it (class `{{sc}}` is `WaitForFirstConsumer`, so the claim waits for a pod), and the only volume of that class sits on a node that does not exist, so the scheduler finds no volume the pod can use and the pod stays Pending. A PV's node affinity is immutable, so the volume has to be recreated. Because the reclaim policy is `Retain` and a local volume has no provisioner, deleting the PV object leaves `/mnt/disks/{{app}}` untouched. The volume is not bound, so it can be deleted at once: delete the PV and create it again with `values: [w-1]` (same name, path, class, size, `Retain`). The scheduler then binds the waiting claim to it and starts the pod; neither the claim nor the Deployment needs to be touched.

## What the verifier checks
PV `{{app}}-pv`: local path `/mnt/disks/{{app}}`, affinity `w-1` only, class `{{sc}}`, Retain. Claim Bound to it. The pod runs on `w-1`, the rollout is complete, the Service returns `{{app}} records {{token}}`. Guards: the data file on `w-1` unchanged; Deployment pod template and Service unchanged.

## Why shortcuts fail
A hostPath volume without affinity works by accident on a one-worker cluster but is not a local volume. A claim in the default class gets a new, empty volume, so the records are not served. Affinity to `cp-1` points at a node that has neither the data nor room for the pod.
