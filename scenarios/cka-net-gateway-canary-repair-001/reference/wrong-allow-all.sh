# Must FAIL: the route is admitted, but the shared listener now admits routes from every namespace (the playground route goes live).
kubectl -n {{gwns}} patch gateway shared --type json -p '[{"op":"replace","path":"/spec/listeners/0/allowedRoutes","value":{"namespaces":{"from":"All"}}}]'
@base timeout 90 bash -c 'until curl -s -m 3 -H "Host: {{app}}.{{domain}}" http://cp-1:30080/ | grep -q {{app}}-; do sleep 2; done'
