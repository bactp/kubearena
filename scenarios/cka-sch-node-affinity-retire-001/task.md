Create a Deployment `{{app}}` in namespace `{{ns}}`: 3 replicas of a container named `worker`, image `busybox:1.36.1`, command `sh -c "exec sleep 3600"`.

Its pods are placed by the following rules (node labels show the pool, the hardware generation and the disk type of each node):

1. They must only be scheduled on nodes of the pool `{{pool}}`.
2. They must never be scheduled on hardware generation `gen1`, which is being retired.
3. Among the allowed nodes they should prefer nodes with SSD disks, with a preference weight of {{weight}}.

Express these rules with **node affinity** (no `nodeSelector`, no `nodeName`). Do not change any node labels. All 3 pods must be running when you are done.
