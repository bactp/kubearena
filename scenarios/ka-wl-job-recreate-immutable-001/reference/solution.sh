# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get job {{job}} -o yaml
kubectl replace --force -f /tmp/kubearena-oracle/{{ns}}/oracle-job.yaml
kubectl -n {{ns}} wait --for=condition=complete job/{{job}} --timeout=150s
