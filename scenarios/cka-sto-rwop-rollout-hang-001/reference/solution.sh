# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get pods -l app={{app}} -o wide
kubectl -n {{ns}} get events --field-selector reason=FailedScheduling
kubectl -n {{ns}} get pvc {{app}}-data -o yaml
kubectl -n {{ns}} patch deployment {{app}} --type=merge -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=180s
