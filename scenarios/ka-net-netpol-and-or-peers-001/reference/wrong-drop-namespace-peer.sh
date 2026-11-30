# Must FAIL: only the podSelector peer is left; it matches role=api pods of {{ns}} itself and blocks the prod api pod.
kubectl -n {{ns}} patch networkpolicy {{app}}-ingress --type json -p '[{"op":"remove","path":"/spec/ingress/0/from/0"}]'
