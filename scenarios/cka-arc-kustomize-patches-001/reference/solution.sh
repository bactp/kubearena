# Hidden oracle. One command per line, replayed through the Tool Gateway.
kubectl kustomize /tmp/kubearena-oracle/{{ns}}/overlays/good
kubectl apply -k /tmp/kubearena-oracle/{{ns}}/overlays/good
kubectl -n {{ns}} rollout status deployment/{{app}}-web-stg --timeout=150s
kubectl -n {{ns}} rollout status deployment/{{app}}-worker-stg --timeout=150s
