# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get pods -l app={{app}} --show-labels
kubectl -n {{ns}} get service {{app}} {{app}}-preview -o wide
kubectl -n {{ns}} patch service {{app}} -p '{"spec":{"selector":{"app":"{{app}}","slot":"green"}}}'
kubectl -n {{ns}} patch service {{app}}-preview -p '{"spec":{"selector":{"app":"{{app}}","slot":"blue"}}}'
kubectl -n {{ns}} get endpointslices -l kubernetes.io/service-name={{app}}
