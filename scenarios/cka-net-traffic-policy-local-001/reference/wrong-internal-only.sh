# Must FAIL: pods on cp-1 get answers now, but the node port on cp-1 still only serves node-local endpoints (there are none).
kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"internalTrafficPolicy":"Cluster"}}'
