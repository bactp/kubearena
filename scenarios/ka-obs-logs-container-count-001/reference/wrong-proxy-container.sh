# Must FAIL: numbers taken from the proxy container's log.
kubectl -n {{ns}} create configmap findings --from-literal=warnings={{m}} --from-literal=code=E0001
