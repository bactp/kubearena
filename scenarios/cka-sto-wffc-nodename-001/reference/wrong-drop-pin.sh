# Must FAIL: nodeName is removed without any replacement, so the pod is no longer pinned to cp-1.
kubectl -n {{ns}} patch deployment {{app}} --type=json -p '[{"op":"remove","path":"/spec/template/spec/nodeName"}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
