# Must FAIL: right count for app, but the code of the proxy's warnings.
kubectl -n {{ns}} create configmap findings --from-literal=warnings={{n}} --from-literal=code=E0001
