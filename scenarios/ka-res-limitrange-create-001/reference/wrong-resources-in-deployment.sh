# Must FAIL: the values are copied into the Deployment instead of a namespace policy.
kubectl -n {{ns}} set resources deployment/{{app}} --requests=cpu=50m,memory=32Mi --limits=cpu=200m,memory=128Mi
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
