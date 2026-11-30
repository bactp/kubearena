# Gateway and HTTPRoute with path and header matches

## Approach
```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata: {name: {{gw}}, namespace: {{ns}}}
spec:
  gatewayClassName: traefik
  listeners:
  - {name: web, protocol: HTTP, port: 8000, hostname: {{host}}}
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: {name: {{app}}-routes, namespace: {{ns}}}
spec:
  parentRefs: [{name: {{gw}}, sectionName: web}]
  hostnames: [{{host}}]
  rules:
  - matches:
    - path: {type: PathPrefix, value: /api}
    - headers: [{name: X-Client, value: {{client}}}]
    backendRefs: [{name: {{app}}-api, port: 8080}]
  - matches: [{path: {type: PathPrefix, value: /}}]
    backendRefs: [{name: {{app}}-web, port: 80}]
```
Traefik maps a Gateway listener to its entrypoint with the same port: `web` listens on 8000 inside the pod, which the Traefik Service publishes as node port 30080. When several rules match, the Gateway API prefers the longer path prefix and then the match with more header conditions, so `/api` and the header rule win over `/`.

## What the verifier checks
From `base`: `/api` and `/api/orders/7` reach the api pods, a request with `X-Client: {{client}}` on `/catalog/shoes` reaches the api pods, `/`, `/catalog/shoes` and `/help` reach the web pods; another host gets 404. The Gateway is Programmed with class traefik and the listener hostname; the HTTPRoute is Accepted with resolved references; Services and Deployments are unchanged.

## Why shortcuts fail
A listener on port 80 has no Traefik entrypoint, so the Gateway is not programmed. An `Exact` match on `/api` misses `/api/orders/7`. Putting the path and the header into one match ANDs them.
