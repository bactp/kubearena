# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} describe service {{app}}
kubectl -n {{ns}} get endpointslices -l kubernetes.io/service-name={{app}} --show-labels
kubectl -n {{ns}} patch service {{app}} -p '{"spec":{"selector":{"app":"{{app}}"}}}'
kubectl -n {{ns}} get endpointslices -l kubernetes.io/service-name={{app}}
