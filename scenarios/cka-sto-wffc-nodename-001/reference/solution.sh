# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} describe pvc {{app}}-data
kubectl get storageclass standard -o yaml
kubectl -n {{ns}} get deployment {{app}} -o yaml
kubectl -n {{ns}} patch deployment {{app}} --type=json -p '[{"op":"remove","path":"/spec/template/spec/nodeName"},{"op":"add","path":"/spec/template/spec/nodeSelector","value":{"kubernetes.io/hostname":"cp-1"}}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
