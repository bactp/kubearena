# Must FAIL: hardened-rt is just as unavailable on this node as sandboxed-rt.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"replace","path":"/spec/template/spec/runtimeClassName","value":"hardened-rt"}]'
