# Must FAIL: token automounting is switched off on the pod template only; the ServiceAccount still automounts its token by default.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-sa-automount.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-deploy-podautomount.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
