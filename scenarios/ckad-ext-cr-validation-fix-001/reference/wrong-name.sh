# Must FAIL: a correct Reservation was created under a different name.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-name.yaml
