# Must FAIL: the projected token has no audience of its own (it would carry the API server's default audience).
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-sa.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-deploy-noaud.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
