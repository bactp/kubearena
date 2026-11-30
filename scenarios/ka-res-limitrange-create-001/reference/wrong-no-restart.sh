# Must FAIL: the LimitRange only applies to pods created after it exists; the running pods keep no resources.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-limitrange.yaml
