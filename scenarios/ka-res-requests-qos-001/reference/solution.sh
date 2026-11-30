# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get pods -o wide
kubectl -n {{ns}} get pods -l role=worker -o jsonpath={.items[*].status.qosClass}
kubectl -n {{ns}} set resources deployment/{{app}}-worker --requests=cpu=50m,memory=32Mi --limits=cpu=50m,memory=32Mi
kubectl -n {{ns}} rollout status deployment/{{app}}-worker --timeout=90s
