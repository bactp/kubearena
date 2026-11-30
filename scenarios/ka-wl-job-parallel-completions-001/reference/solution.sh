# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-job.yaml
kubectl -n {{ns}} wait --for=condition=complete job/{{job}} --timeout=150s
kubectl -n {{ns}} get pods
