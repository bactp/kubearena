# Must FAIL: deleting the unusable class does not make the pods start and removes a cluster object (guard).
kubectl delete runtimeclass sandboxed-rt
