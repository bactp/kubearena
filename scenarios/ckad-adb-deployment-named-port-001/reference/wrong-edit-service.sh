# Must FAIL: the port is left unnamed and the Service is edited to a numeric targetPort instead (traffic works, the Service was not to be modified).
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-unnamed.yaml
kubectl -n {{ns}} patch service {{app}} --type json -p '[{"op":"replace","path":"/spec/ports/0/targetPort","value":{{port}}}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
