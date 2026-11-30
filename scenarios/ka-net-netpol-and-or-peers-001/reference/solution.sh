# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} get networkpolicy {{app}}-ingress -o yaml
kubectl get namespaces --show-labels
kubectl -n {{ns}} patch networkpolicy {{app}}-ingress --type json -p '[{"op":"replace","path":"/spec/ingress/0/from","value":[{"namespaceSelector":{"matchLabels":{"env":"prod"}},"podSelector":{"matchLabels":{"role":"api"}}}]}]'
