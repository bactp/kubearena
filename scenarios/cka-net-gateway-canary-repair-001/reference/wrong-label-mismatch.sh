# Must FAIL: the listener selects gateway-access=shared, but the namespace got a different label value, so the route stays rejected.
kubectl label namespace {{ns}} gateway-access=true
kubectl -n {{gwns}} patch gateway shared --type json -p '[{"op":"replace","path":"/spec/listeners/0/allowedRoutes","value":{"namespaces":{"from":"Selector","selector":{"matchLabels":{"gateway-access":"shared"}}}}}]'
