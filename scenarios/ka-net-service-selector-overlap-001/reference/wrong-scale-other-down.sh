# Must FAIL: one Service is narrowed, the other application is switched off (replicas guard, endpoint count).
kubectl -n {{ns}} patch service {{a}} --type merge -p '{"spec":{"selector":{"app":"storefront","component":"{{a}}"}}}'
kubectl -n {{ns}} scale deployment {{b}} --replicas=0
