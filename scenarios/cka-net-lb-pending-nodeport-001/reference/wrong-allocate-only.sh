# Must FAIL: node ports are allocated again, but the API server picks a random port instead of {{np}}.
kubectl -n {{ns}} patch service {{app}}-lb --type merge -p '{"spec":{"allocateLoadBalancerNodePorts":true}}'
