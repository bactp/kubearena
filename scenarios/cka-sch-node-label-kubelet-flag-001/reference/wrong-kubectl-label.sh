# Must FAIL: only the object is relabelled; the kubelet flag still says tier=batch (a re-registered node would get it again).
kubectl label node w-1 tier=web --overwrite
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
