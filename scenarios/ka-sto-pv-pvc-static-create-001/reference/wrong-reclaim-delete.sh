# Must FAIL: the reclaim policy is Delete instead of Retain.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-pv-delete.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pvc.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pod.yaml
kubectl -n {{ns}} wait --for=condition=Ready pod/{{app}} --timeout=120s
