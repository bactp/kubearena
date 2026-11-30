# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get endpointslices -l kubernetes.io/service-name={{app}}
kubectl -n {{ns}} logs deployment/{{app}}
kubectl -n {{ns}} set env deployment/{{app}} BIND_ADDRESS=0.0.0.0
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
