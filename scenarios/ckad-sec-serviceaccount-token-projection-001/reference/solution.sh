# Hidden oracle. One command per line, replayed through the Tool Gateway.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-sa.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-deploy.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
kubectl -n {{ns}} logs deployment/{{app}}
