# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n {{ns}} logs deployment/client --tail=5
kubectl -n {{ns}} exec deployment/client -- cat /etc/resolv.conf
kubectl -n {{ns}} patch deployment client --type json -p '[{"op":"replace","path":"/spec/template/spec/dnsPolicy","value":"ClusterFirst"},{"op":"remove","path":"/spec/template/spec/dnsConfig"}]'
kubectl -n {{ns}} rollout status deployment/client --timeout=90s
