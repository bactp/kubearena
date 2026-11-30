# Must FAIL: the listener selects labelled namespaces, but the application namespace was never labelled, so the route stays rejected.
kubectl -n {{gwns}} patch gateway shared --type json -p '[{"op":"replace","path":"/spec/listeners/0/allowedRoutes","value":{"namespaces":{"from":"Selector","selector":{"matchLabels":{"gateway-access":"shared"}}}}}]'
