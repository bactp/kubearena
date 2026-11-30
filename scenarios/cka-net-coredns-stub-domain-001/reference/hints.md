# Hints
1. Look at the `Corefile` in ConfigMap `kube-system/coredns`. Which server block handles `{{zone}}`, and where does it send the queries? Compare that address with what exists in `{{ns}}-dns` now.
2. The block forwards to an address that belonged to the old pod. Pod addresses change whenever a pod is replaced; a Service address does not.
3. Point the `forward` of the `{{zone}}:53` block at the ClusterIP of Service `resolver` and keep the `.:53` block as it is. Restart CoreDNS (or wait for the reload).
