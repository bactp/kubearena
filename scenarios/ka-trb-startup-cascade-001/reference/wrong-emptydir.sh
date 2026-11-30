# Must FAIL: replacing the volume with an emptyDir starts the pods, but the page is not the greeting from the ConfigMap.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"replace","path":"/spec/template/spec/volumes/0","value":{"name":"site","emptyDir":{}}}]'
