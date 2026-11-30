# Must FAIL: the claim is mounted, but the whole volume instead of the journal subdirectory only.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"replace","path":"/spec/template/spec/volumes/0","value":{"name":"state","persistentVolumeClaim":{"claimName":"{{app}}-store"}}}]'
