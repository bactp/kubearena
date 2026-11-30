# Must FAIL: only the namespaceSelector peer is left; every pod of {{ns}}-prod, batch included, still gets in.
kubectl -n {{ns}} patch networkpolicy {{app}}-ingress --type json -p '[{"op":"remove","path":"/spec/ingress/0/from/1"}]'
