# Must FAIL: the volume has another class, so the claim stays Pending and the Pod cannot start.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-pv-class.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pvc.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pod.yaml
