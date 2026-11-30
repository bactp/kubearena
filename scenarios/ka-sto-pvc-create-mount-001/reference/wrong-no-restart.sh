# Must FAIL: the claim is mounted correctly, but the pod was never replaced, so the data survival is not shown.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pvc.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-deploy.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=180s
