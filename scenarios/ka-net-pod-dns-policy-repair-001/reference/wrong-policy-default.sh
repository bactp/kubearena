# Must FAIL: dnsPolicy Default makes the pod use the node's resolver, which does not know cluster Service names.
kubectl -n {{ns}} patch deployment client --type json -p '[{"op":"replace","path":"/spec/template/spec/dnsPolicy","value":"Default"},{"op":"remove","path":"/spec/template/spec/dnsConfig"}]'
