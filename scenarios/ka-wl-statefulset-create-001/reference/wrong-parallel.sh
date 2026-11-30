# Must FAIL: pods are created in parallel instead of in order.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-parallel.yaml
kubectl -n {{ns}} rollout status statefulset/{{app}} --timeout=240s
