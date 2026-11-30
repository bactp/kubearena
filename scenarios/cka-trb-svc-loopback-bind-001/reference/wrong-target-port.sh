# Must FAIL: the Service is blamed and its targetPort changed; nothing listens there and the Service was modified.
kubectl -n {{ns}} patch service {{app}} --type=json -p '[{"op":"replace","path":"/spec/ports/0/targetPort","value":8080}]'
