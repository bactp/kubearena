# Must FAIL: the app works as root, but the identity guard forbids it.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"replace","path":"/spec/template/spec/securityContext","value":{"runAsUser":0,"runAsNonRoot":false}}]'
