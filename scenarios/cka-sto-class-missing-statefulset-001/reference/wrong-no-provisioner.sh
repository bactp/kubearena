# Must FAIL: a class without a dynamic provisioner exists, but no volume is ever created, so the pods stay Pending.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-nop-sc.yaml
kubectl -n {{ns}} get pods
