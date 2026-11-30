# Must FAIL: host storage instead of the Pod-level emptyDir.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-hostpath.yaml
kubectl -n {{ns}} wait --for=condition=Ready pod/{{app}} --timeout=120s
