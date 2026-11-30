# Must FAIL: production selects both releases (the slot label is dropped), so requests are answered by blue and by green.
kubectl -n {{ns}} patch service {{app}} --type=merge -p '{"spec":{"selector":{"app":"{{app}}","slot":null}}}'
kubectl -n {{ns}} patch service {{app}}-preview -p '{"spec":{"selector":{"app":"{{app}}","slot":"blue"}}}'
