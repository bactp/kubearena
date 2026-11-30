# Must FAIL: the Service is published on the node port, but requests are still spread over all replicas.
kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"type":"NodePort","ports":[{"name":"http","protocol":"TCP","port":80,"targetPort":{{port}},"nodePort":{{np}}}]}}'
