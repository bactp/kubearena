# Must FAIL: only the CPU numbers are fixed; the 2Gi memory limit still breaks limits.memory, so no pod is admitted.
kubectl -n {{ns}} set resources deployment/{{app}} --requests=cpu=100m --limits=cpu=200m
