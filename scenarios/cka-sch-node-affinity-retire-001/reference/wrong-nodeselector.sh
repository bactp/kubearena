# Must FAIL: the hard rules are a nodeSelector (pods land correctly) but the task asks for node affinity.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-nodeselector.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
