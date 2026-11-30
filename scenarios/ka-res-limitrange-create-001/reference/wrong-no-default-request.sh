# Must FAIL: without defaultRequest the request defaults to the limit (200m), not 50m.
kubectl apply -f /tmp/kubearena-oracle/{{ns}}/oracle-wrong-norequest.yaml
kubectl -n {{ns}} rollout restart deployment/{{app}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
