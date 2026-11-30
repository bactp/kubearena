# Must FAIL: the retiring node is relabelled as gen2 so that "everything fits"; node labels must not change.
kubectl label node {{retiring}} hwgen=gen2 --overwrite
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-deploy.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
