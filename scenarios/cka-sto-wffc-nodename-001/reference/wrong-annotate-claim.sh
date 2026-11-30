# Must FAIL: the claim is annotated by hand with the node the scheduler would have chosen; it binds, but the pod still bypasses the scheduler.
kubectl -n {{ns}} annotate pvc {{app}}-data volume.kubernetes.io/selected-node=cp-1
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
