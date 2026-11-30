# Must FAIL: scaling to 0 and back finishes this update, but the strategy still surges and the next update hangs again.
kubectl -n {{ns}} scale deployment {{app}} --replicas=0
kubectl -n {{ns}} wait --for=delete pod -l app={{app}} --timeout=90s
kubectl -n {{ns}} scale deployment {{app}} --replicas=1
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=180s
