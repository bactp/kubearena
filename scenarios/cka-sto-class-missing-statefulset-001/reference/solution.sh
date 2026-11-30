# Hidden oracle. One command per line, replayed through the Tool Gateway.
kubectl get storageclass
kubectl get storageclass standard -o yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-sc.yaml
kubectl -n {{ns}} rollout status statefulset/{{app}} --timeout=180s
