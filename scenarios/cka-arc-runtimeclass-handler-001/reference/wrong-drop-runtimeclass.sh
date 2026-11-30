# Must FAIL: pods run once the field is gone, but the policy requires a declared RuntimeClass.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"remove","path":"/spec/template/spec/runtimeClassName"}]'
