# Must FAIL: the volume is recreated with affinity to the control-plane node, where the data is not (and where the pod is not allowed).
kubectl delete pv {{app}}-pv --wait=true
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-cp.yaml
