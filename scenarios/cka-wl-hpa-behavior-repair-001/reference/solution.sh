# Hidden oracle. One command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get hpa {{app}}-hpa -o yaml
kubectl -n {{ns}} set resources deployment/{{app}} --requests=cpu=100m
kubectl replace -f /tmp/kubearena-oracle/{{ns}}/oracle-hpa.yaml
