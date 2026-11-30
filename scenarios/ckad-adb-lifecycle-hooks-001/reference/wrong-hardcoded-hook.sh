# Must FAIL: the page looks right, but the hook hard-codes the banner and uses $(hostname); the two variables are missing.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-noenv.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
