# Must FAIL: everything is fixed except that the port is referenced by number instead of by name as required.
kubectl -n {{ns}} patch ingress {{app}} --type json -p '[{"op":"replace","path":"/spec/ingressClassName","value":"{{class}}"},{"op":"replace","path":"/spec/rules/0/http/paths/0/backend/service","value":{"name":"{{app}}","port":{"number":8080}}}]'
