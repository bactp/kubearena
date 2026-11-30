# Must FAIL: the hostname is right but, without a subdomain naming the Service, no DNS record exists for it.
kubectl -n {{ns}} patch deployment db --type json -p '[{"op":"replace","path":"/spec/template/spec/hostname","value":"{{host}}"}]'
