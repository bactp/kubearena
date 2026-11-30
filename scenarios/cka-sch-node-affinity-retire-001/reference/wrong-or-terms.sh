# Must FAIL: pool and generation are written as two nodeSelectorTerms, which are ORed: the retiring gen1 node is allowed.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-or-terms.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
