# Must FAIL: the port answers, but the Service is no longer of type LoadBalancer and would never get its external IP.
kubectl -n {{ns}} patch service {{app}}-lb --type merge -p '{"spec":{"type":"NodePort","allocateLoadBalancerNodePorts":null,"ports":[{"name":"http","protocol":"TCP","port":80,"targetPort":{{port}},"nodePort":{{np}}}]}}'
