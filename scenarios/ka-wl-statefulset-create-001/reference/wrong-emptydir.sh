# Must FAIL: an emptyDir volume instead of a claim template: no per-pod claims.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-emptydir.yaml
kubectl -n {{ns}} rollout status statefulset/{{app}} --timeout=240s
