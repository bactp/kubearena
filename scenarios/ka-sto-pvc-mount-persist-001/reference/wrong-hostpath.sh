# Must FAIL: a hostPath volume survives a restart on one node but is not the provided claim.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"replace","path":"/spec/template/spec/volumes/0","value":{"name":"state","hostPath":{"path":"/tmp/{{app}}-state","type":"DirectoryOrCreate"}}}]'
