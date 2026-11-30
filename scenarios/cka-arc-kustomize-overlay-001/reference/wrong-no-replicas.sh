# Must FAIL: the overlay keeps one replica.
kubectl apply -k /tmp/kubearena-oracle/{{ns}}/overlays/noreplicas
kubectl -n {{ns}} rollout status deployment/prod-{{app}} --timeout=100s
