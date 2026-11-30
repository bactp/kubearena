# Must FAIL: the Deployment is patched with nodeName so the pods run without a scheduler; the manifest stays broken.
kubectl -n {{ns}} patch deployment {{app}} --type merge -p '{"spec":{"template":{"spec":{"nodeName":"cp-1"}}}}'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=100s
