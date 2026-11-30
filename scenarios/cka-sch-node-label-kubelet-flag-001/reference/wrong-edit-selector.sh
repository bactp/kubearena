# Must FAIL: the Deployment is changed to select the batch tier.
kubectl -n {{ns}} patch deployment {{app}} --type=merge -p '{"spec":{"template":{"spec":{"nodeSelector":{"tier":"batch"}}}}}'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
