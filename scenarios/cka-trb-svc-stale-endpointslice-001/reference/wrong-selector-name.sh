# Must FAIL: the selector uses a label the pods do not have (the Deployment's name), so the Service still has no endpoints.
kubectl -n {{ns}} patch service {{app}} -p '{"spec":{"selector":{"name":"{{app}}"}}}'
