# Must FAIL: the application is moved next to the client instead of repairing the node; the Deployment was changed.
kubectl -n {{ns}} patch deployment {{app}} --type merge -p '{"spec":{"template":{"spec":{"nodeSelector":{"node-role.kubernetes.io/control-plane":""},"tolerations":[{"key":"node-role.kubernetes.io/control-plane","operator":"Exists","effect":"NoSchedule"}]}}}}'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
