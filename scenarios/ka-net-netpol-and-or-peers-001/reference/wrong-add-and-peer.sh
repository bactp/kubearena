# Must FAIL: a correct combined peer is appended, but the two old peers stay and are still ORed with it.
kubectl -n {{ns}} patch networkpolicy {{app}}-ingress --type json -p '[{"op":"add","path":"/spec/ingress/0/from/-","value":{"namespaceSelector":{"matchLabels":{"env":"prod"}},"podSelector":{"matchLabels":{"role":"api"}}}}]'
