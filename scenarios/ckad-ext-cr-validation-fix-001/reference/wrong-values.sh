# Must FAIL: the manifest is valid, but it describes another party size and the lunch slot.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-values.yaml
