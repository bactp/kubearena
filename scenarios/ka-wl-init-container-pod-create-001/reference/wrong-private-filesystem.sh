# Must FAIL: the init container does not mount the shared volume, so the main container finds no file and exits.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-private.yaml
kubectl -n {{ns}} wait --for=condition=Ready pod/{{app}} --timeout=30s
