# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} describe ingress {{app}}
kubectl -n {{ns}} get service {{app}} -o yaml
kubectl get ingressclass
kubectl -n {{ns}} patch ingress {{app}} --type json -p '[{"op":"replace","path":"/spec/ingressClassName","value":"{{class}}"},{"op":"replace","path":"/spec/rules/0/http/paths/0/backend/service","value":{"name":"{{app}}","port":{"name":"http"}}}]'
