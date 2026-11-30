# Must FAIL: the node port answers on every node, but in-cluster traffic still only goes to endpoints on the client's own node.
kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"externalTrafficPolicy":"Cluster"}}'
