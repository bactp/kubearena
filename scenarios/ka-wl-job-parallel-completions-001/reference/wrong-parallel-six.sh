# Must FAIL: all six pods run at once; the parallelism limit is violated.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-parallel6.yaml
kubectl -n {{ns}} wait --for=condition=complete job/{{job}} --timeout=150s
