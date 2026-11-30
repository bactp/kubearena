# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get pvc {{app}}-store
kubectl -n {{ns}} get deployment {{app}} -o yaml
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"replace","path":"/spec/template/spec/volumes/0","value":{"name":"state","persistentVolumeClaim":{"claimName":"{{app}}-store"}}},{"op":"add","path":"/spec/template/spec/containers/0/volumeMounts/0/subPath","value":"journal"}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=90s
