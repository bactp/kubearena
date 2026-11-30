# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get pods
kubectl -n {{ns}} describe pods -l app={{d}}
kubectl -n {{ns}} patch deployment {{d}} --type json -p '[{"op":"remove","path":"/spec/template/spec/nodeSelector"}]'
kubectl -n {{ns}} rollout status deployment/{{d}} --timeout=120s
