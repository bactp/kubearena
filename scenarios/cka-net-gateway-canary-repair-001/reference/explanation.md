# A cross-namespace canary route that the Gateway rejects

## Root cause
Listener `http` of Gateway `{{gwns}}/shared` has `allowedRoutes.namespaces.from: Same`: routes from `{{ns}}` are not admitted (`Accepted=False`, reason `NotAllowedByListeners`). The route itself (listener name, backend ports) is correct.

## Fix
```
kubectl label namespace {{ns}} gateway-access=shared
kubectl -n {{gwns}} patch gateway shared --type json -p '[{"op":"replace","path":"/spec/listeners/0/allowedRoutes","value":{"namespaces":{"from":"Selector","selector":{"matchLabels":{"gateway-access":"shared"}}}}}]'
```
No ReferenceGrant is needed: the route and its Services are in the same namespace; a route attaching to a Gateway in another namespace is governed by the listener's `allowedRoutes`.

## What the verifier checks
100 requests from `base` to `cp-1:30080` with the application host: 65–92 reach stable pods, 8–35 canary pods, none fail. The route is Accepted with resolved references; the listener uses `from: Selector` and `{{ns}}` carries the label; the route in namespace `playground` (unlabelled) is still not served; the listener's name, port, protocol and hostname, the route's identity, hostnames and weights, and the Services and Deployments are unchanged.

## Why shortcuts fail
`from: All` also admits the playground route. A Selector without the namespace label, or with a label value that does not match, admits nothing.
