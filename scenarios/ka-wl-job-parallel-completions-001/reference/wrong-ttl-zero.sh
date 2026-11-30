# Must FAIL: ttlSecondsAfterFinished: 0 deletes the Job as soon as it finishes.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-ttl.yaml
kubectl -n {{ns}} wait --for=condition=complete job/{{job}} --timeout=150s
