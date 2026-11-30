# Must FAIL: the validation is removed from the definition, so the broken values are accepted, but the CRD changed and the values are still wrong.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-crd-open.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-v1-only.yaml
