# Must FAIL: the release is rolled out with the old strategy and no recorded cause.
kubectl -n {{ns}} set env deployment/{{app}} RELEASE={{v2}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
