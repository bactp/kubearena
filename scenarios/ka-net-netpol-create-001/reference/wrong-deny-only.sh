# Must FAIL: default deny without allow rules breaks the two legitimate flows.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-deny-only.yaml
