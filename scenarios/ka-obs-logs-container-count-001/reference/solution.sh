# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get pods
kubectl -n {{ns}} logs deployment/{{app}} -c app
kubectl -n {{ns}} create configmap findings --from-literal=warnings={{n}} --from-literal=code={{code}}
