# Hints
1. `kubectl -n {{ns}} get service {{app}}-lb` shows a PORT(S) column. Is there a node port for port 80 at all?
2. A LoadBalancer Service normally also gets node ports, but that can be switched off with a field in its spec.
3. Set `spec.allocateLoadBalancerNodePorts: true` and give the port `nodePort: {{np}}` in the same patch; the type stays LoadBalancer.
