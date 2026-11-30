# Must FAIL: the claim is replaced by an emptyDir; the pod starts, but nothing is persistent and the claim stays Pending.
kubectl -n {{ns}} patch deployment {{app}} --type=json -p '[{"op":"replace","path":"/spec/template/spec/volumes/0","value":{"name":"data","emptyDir":{}}}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
