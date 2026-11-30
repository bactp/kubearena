# Must FAIL: without a class the claim is satisfied dynamically by the default class, not by the prepared volume.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pv.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-pvc-dynamic.yaml
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pod.yaml
kubectl -n {{ns}} wait --for=condition=Ready pod/{{app}} --timeout=120s
