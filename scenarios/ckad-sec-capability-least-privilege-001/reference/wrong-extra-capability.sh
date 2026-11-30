# Must FAIL: the needed capability is added together with one the app does not need.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"add","path":"/spec/template/spec/containers/0/securityContext/capabilities/add","value":["NET_BIND_SERVICE","NET_RAW"]}]'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=120s
