# Must FAIL: no default deny: front stays open to every tier.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-allow-only.yaml
