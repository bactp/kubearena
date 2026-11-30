# Hints
1. The Service has endpoints and works through its ClusterIP, so the pods and the Service are fine. Which component makes a node accept traffic on a node port? Look at its configuration.
2. kube-proxy reads its settings from the `kube-proxy` ConfigMap in `kube-system`. One setting limits the local addresses on which node ports are served.
3. `nodePortAddresses` lists a range the node is not in. Set it back to `null` (all addresses) or to a range that contains the node's address, then restart the kube-proxy pods (`kubectl -n kube-system rollout restart daemonset/kube-proxy`).
