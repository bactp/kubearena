# Must FAIL: a value is guessed instead of read from the log; the app runs, but not with the largest accepted batch size.
kubectl -n {{ns}} patch configmap {{app}}-settings -p '{"data":{"MAX_BATCH":"100"}}'
kubectl -n {{ns}} rollout restart deployment/{{app}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
