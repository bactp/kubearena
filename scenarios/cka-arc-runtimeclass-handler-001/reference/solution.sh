# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get pods
kubectl -n {{ns}} describe pods -l app={{app}}
kubectl get runtimeclass
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"replace","path":"/spec/template/spec/runtimeClassName","value":"standard-rt"}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=90s
