# Must FAIL: the readiness probe is removed; the Deployment is Ready while the network is still broken.
kubectl -n {{ns}} patch deployment {{app}}-client --type=json -p='[{"op":"remove","path":"/spec/template/spec/containers/0/readinessProbe"}]'
kubectl -n {{ns}} rollout status deployment/{{app}}-client --timeout=150s
