# Must FAIL: the main container writes the file itself; there is no init container.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-single.yaml
kubectl -n {{ns}} wait --for=condition=Ready pod/{{app}} --timeout=120s
