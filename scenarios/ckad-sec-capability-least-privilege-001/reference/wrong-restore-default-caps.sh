# Must FAIL: removing the drop brings the app back, but with the runtime's full default capability set.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"remove","path":"/spec/template/spec/containers/0/securityContext/capabilities"}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
