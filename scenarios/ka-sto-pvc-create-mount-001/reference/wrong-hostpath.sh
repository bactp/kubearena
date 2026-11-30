# Must FAIL: hostPath storage is not a claim.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pvc.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-hostpath.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
kubectl -n {{ns}} delete pod -l app={{app}} --wait=true
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
