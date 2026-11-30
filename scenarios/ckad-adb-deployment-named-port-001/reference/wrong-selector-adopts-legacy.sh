# Must FAIL: the selector is only app={{app}} (what `kubectl create deployment` produces); it matches the orphan
# ReplicaSet {{app}}-v1, which the Deployment adopts as an old revision and scales to zero.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-adopt.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
