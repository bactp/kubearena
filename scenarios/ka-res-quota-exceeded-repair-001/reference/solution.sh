# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} describe deployment {{app}}
kubectl -n {{ns}} describe resourcequota compute
kubectl -n {{ns}} set resources deployment/{{app}} --requests=cpu=100m,memory=64Mi --limits=cpu=200m,memory=128Mi
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=90s
