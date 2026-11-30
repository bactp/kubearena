# Must FAIL: the variable is overridden in the pod spec instead of the ConfigMap being repaired.
kubectl -n {{ns}} set env deployment/{{app}} MAX_BATCH={{max}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
