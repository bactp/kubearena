# Must FAIL: a privileged container (escalation allowed) binds port 80 but holds every capability.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/securityContext","value":{"privileged":true,"allowPrivilegeEscalation":true,"capabilities":{"drop":["ALL"]}}}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
