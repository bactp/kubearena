# Must FAIL: production is switched, but the preview Service still points at green, so blue is not reachable for rollback.
kubectl -n {{ns}} patch service {{app}} -p '{"spec":{"selector":{"app":"{{app}}","slot":"green"}}}'
