# Must FAIL: everything right, but the container port has no name, so the Service's named targetPort resolves to nothing.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-unnamed.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
