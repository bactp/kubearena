# Must FAIL: a Deployment with one shared claim is not a StatefulSet with stable per-pod storage.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-deploy.yaml
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
