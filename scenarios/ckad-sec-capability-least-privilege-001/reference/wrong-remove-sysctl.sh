# Must FAIL: dropping the pod sysctl lets the app bind port 80 with no capability at all; the task asks for exactly one.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"remove","path":"/spec/template/spec/securityContext/sysctls"}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
