# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-pod.yaml
kubectl -n {{ns}} wait --for=condition=Ready pod/{{app}} --timeout=120s
kubectl -n {{ns}} logs {{app}} -c app
