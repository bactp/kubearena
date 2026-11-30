# Must FAIL: a valid certificate without any permission.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-csr.yaml
kubectl certificate approve {{user}}-access
