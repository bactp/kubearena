# Must FAIL: NET_BIND_SERVICE is added, but the default capability set is not dropped first.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-nodrop.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
