# Must FAIL: only the Service name is corrected; port reference and class stay wrong.
kubectl -n {{ns}} patch ingress {{app}} --type json -p '[{"op":"replace","path":"/spec/rules/0/http/paths/0/backend/service/name","value":"{{app}}"}]'
