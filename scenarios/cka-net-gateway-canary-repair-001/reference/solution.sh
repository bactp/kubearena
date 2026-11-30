# Hidden oracle. Plain lines are kubectl through the gateway; `@host command` runs as root on that host.
kubectl -n {{ns}} get httproute {{app}} -o yaml
kubectl -n {{gwns}} get gateway shared -o yaml
kubectl label namespace {{ns}} gateway-access=shared
kubectl -n {{gwns}} patch gateway shared --type json -p '[{"op":"replace","path":"/spec/listeners/0/allowedRoutes","value":{"namespaces":{"from":"Selector","selector":{"matchLabels":{"gateway-access":"shared"}}}}}]'
@base timeout 90 bash -c 'until curl -s -m 3 -H "Host: {{app}}.{{domain}}" http://cp-1:30080/ | grep -q {{app}}-; do sleep 2; done'
