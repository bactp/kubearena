# Must FAIL: the strategy is fixed, but the update is rolled back instead of finished; release {{v1}} is served.
kubectl -n {{ns}} patch deployment {{app}} --type=merge -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
kubectl -n {{ns}} rollout undo deployment/{{app}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=180s
