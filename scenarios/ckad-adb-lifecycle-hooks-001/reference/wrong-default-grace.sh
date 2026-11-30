# Must FAIL: everything right except the termination grace period, which stays at the default 30 s.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-grace.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
