# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl get nodes -L pool,hwgen,disktype
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-deploy.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
kubectl -n {{ns}} get pods -o wide
