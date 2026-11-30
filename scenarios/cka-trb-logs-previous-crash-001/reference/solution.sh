# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get pods -l app={{app}}
kubectl -n {{ns}} logs deployment/{{app}}
kubectl -n {{ns}} logs deployment/{{app}} --previous
kubectl -n {{ns}} patch configmap {{app}}-settings -p '{"data":{"MAX_BATCH":"{{max}}"}}'
kubectl -n {{ns}} rollout restart deployment/{{app}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
