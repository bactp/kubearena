# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pvc.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-deploy.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=180s
kubectl -n {{ns}} delete pod -l app={{app}} --wait=true
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=180s
