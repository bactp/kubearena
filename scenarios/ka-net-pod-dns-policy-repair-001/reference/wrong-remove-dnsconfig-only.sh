# Must FAIL: dnsPolicy None without any nameserver is rejected by the API, so nothing changes.
kubectl -n {{ns}} patch deployment client --type json -p '[{"op":"remove","path":"/spec/template/spec/dnsConfig"}]'
