# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl kustomize /tmp/kubearena-oracle/{{ns}}/overlays/good
kubectl apply -k /tmp/kubearena-oracle/{{ns}}/overlays/good
kubectl -n {{ns}} rollout status deployment/prod-{{app}} --timeout=150s
