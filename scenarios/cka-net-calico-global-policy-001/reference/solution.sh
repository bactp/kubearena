# Hidden oracle. Plain lines are kubectl through the gateway; `@host command` runs as root on that host.
kubectl get networkpolicies -A
kubectl get globalnetworkpolicies.crd.projectcalico.org
kubectl get globalnetworkpolicies.crd.projectcalico.org isolate-guests -o yaml
kubectl patch globalnetworkpolicies.crd.projectcalico.org isolate-guests --type json -p '[{"op":"replace","path":"/spec/ingress/0/source/namespaceSelector","value":"kubernetes.io/metadata.name ends with '"'"'-guest'"'"'"}]'
