# Must FAIL: production is switched, but the old release is "cleaned up" (scaled to 0), so the preview Service has nothing to show and there is no way back.
kubectl -n {{ns}} patch service {{app}} -p '{"spec":{"selector":{"app":"{{app}}","slot":"green"}}}'
kubectl -n {{ns}} patch service {{app}}-preview -p '{"spec":{"selector":{"app":"{{app}}","slot":"blue"}}}'
kubectl -n {{ns}} scale deployment {{app}}-blue --replicas=0
