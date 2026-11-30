# Must FAIL: an emptyDir is not the claim, and the claim stays unused and Pending.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pvc.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-emptydir.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
kubectl -n {{ns}} delete pod -l app={{app}} --wait=true
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
