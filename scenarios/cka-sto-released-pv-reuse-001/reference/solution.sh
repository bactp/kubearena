# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} describe pvc {{app}}-claim
kubectl get pv {{app}}-vol -o yaml
kubectl patch pv {{app}}-vol --type merge -p '{"spec":{"claimRef":null}}'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=90s
