# Must FAIL: user, groups and capabilities are right, but fsGroup is missing, so /data keeps its default group.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-nofsgroup.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
