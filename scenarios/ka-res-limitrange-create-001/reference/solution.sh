# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-limitrange.yaml
kubectl -n {{ns}} rollout restart deployment/{{app}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
