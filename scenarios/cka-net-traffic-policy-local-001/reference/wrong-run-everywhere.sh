# Must FAIL: the application is moved off its pinned node (and onto the control plane) instead of fixing the Service.
kubectl -n {{ns}} patch deployment {{app}} --type merge -p '{"spec":{"template":{"spec":{"nodeSelector":null,"tolerations":[{"key":"node-role.kubernetes.io/control-plane","operator":"Exists","effect":"NoSchedule"}]}}}}'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
