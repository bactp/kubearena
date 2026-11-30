# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get pods --show-labels
kubectl -n {{ns}} get endpoints
kubectl -n {{ns}} patch service {{a}} --type merge -p '{"spec":{"selector":{"app":"storefront","component":"{{a}}"}}}'
kubectl -n {{ns}} patch service {{b}} --type merge -p '{"spec":{"selector":{"app":"storefront","component":"{{b}}"}}}'
