# Must FAIL: the HPA is complete, but the Deployment declares no CPU request, so utilisation can never be computed.
kubectl replace -f /tmp/kubearena-oracle/{{ns}}/oracle-hpa.yaml
