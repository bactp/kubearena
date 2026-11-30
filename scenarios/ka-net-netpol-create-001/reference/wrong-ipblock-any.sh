# Must FAIL: an ipBlock of 0.0.0.0/0 admits every pod, so nothing is restricted.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-ipblock.yaml
