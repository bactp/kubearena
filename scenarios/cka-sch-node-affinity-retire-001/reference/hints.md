# Hints
1. `kubectl get nodes -L pool,hwgen,disktype` shows which nodes are in the pool, which generation they are and which have SSDs.
2. `kubectl explain deployment.spec.template.spec.affinity.nodeAffinity`: hard rules go in `requiredDuringSchedulingIgnoredDuringExecution`, soft ones in `preferredDuringSchedulingIgnoredDuringExecution` with a `weight`. Expressions inside one `matchExpressions` list are ANDed; separate `nodeSelectorTerms` are ORed.
3. One term with `pool In [{{pool}}]` and `hwgen NotIn [gen1]`, plus a preferred term (weight {{weight}}) with `disktype In [ssd]`. The only SSD node is the retiring one: the hard rule wins, so all pods end up on the other worker.
