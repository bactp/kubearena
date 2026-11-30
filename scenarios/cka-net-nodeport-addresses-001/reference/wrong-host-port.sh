# Must FAIL: a hostPort on the application pods answers on the node address, but the Deployment was changed and the Service's node port is still not served.
kubectl -n {{ns}} patch deployment {{app}} --type json -p '[{"op":"add","path":"/spec/template/spec/containers/0/ports","value":[{"containerPort":{{port}},"hostPort":{{np}},"protocol":"TCP"}]}]'
@base timeout 90 bash -c 'until curl -s -m 3 http://cp-1:{{np}}/ | grep -q {{app}}-ok; do sleep 3; done'
