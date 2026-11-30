# Must FAIL: the CPU request is added, the scale-down behavior is missing.
kubectl -n {{ns}} set resources deployment/{{app}} --requests=cpu=100m
