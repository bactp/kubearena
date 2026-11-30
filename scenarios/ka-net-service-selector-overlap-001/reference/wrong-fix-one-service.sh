# Must FAIL: only one of the two Services is narrowed.
kubectl -n {{ns}} patch service {{a}} --type merge -p '{"spec":{"selector":{"app":"storefront","component":"{{a}}"}}}'
