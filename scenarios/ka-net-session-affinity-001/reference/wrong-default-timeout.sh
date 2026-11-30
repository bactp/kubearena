# Must FAIL: stickiness by client IP and the node port are set, but the affinity keeps the default timeout (10800 s), not the required one.
kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"type":"NodePort","ports":[{"name":"http","protocol":"TCP","port":80,"targetPort":{{port}},"nodePort":{{np}}}],"sessionAffinity":"ClientIP"}}'
