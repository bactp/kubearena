# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get service {{svc}} -o yaml
kubectl -n {{ns}} get deployment db -o yaml
kubectl -n {{ns}} patch deployment db --type json -p '[{"op":"replace","path":"/spec/template/spec/hostname","value":"{{host}}"},{"op":"add","path":"/spec/template/spec/subdomain","value":"{{svc}}"}]'
kubectl -n {{ns}} rollout status deployment/db --timeout=90s
