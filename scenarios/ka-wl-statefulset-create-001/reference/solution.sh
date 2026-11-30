# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-sts.yaml
kubectl -n {{ns}} rollout status statefulset/{{app}} --timeout=240s
kubectl -n {{ns}} get pods,pvc
