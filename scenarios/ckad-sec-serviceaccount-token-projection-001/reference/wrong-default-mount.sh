# Must FAIL: the ServiceAccount does not switch off token automounting, so the default token is still mounted.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-sa-automount.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-deploy.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
