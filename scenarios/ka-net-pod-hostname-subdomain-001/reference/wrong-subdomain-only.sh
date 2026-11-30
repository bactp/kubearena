# Must FAIL: the pod is now published under its old hostname, not the required one.
kubectl -n {{ns}} patch deployment db --type json -p '[{"op":"add","path":"/spec/template/spec/subdomain","value":"{{svc}}"}]'
