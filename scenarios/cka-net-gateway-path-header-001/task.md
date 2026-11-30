The cluster runs Traefik as its Gateway API implementation: GatewayClass `traefik` is installed. Traefik serves plain HTTP Gateway listeners on **port 8000**; from outside the cluster that port is reached as node port **30080** on any node (for example `http://cp-1:30080/` from your workstation, with the right `Host` header).

Namespace `{{ns}}` runs two Services: `{{app}}-web` (port 80) and `{{app}}-api` (port 8080). Publish them for host `{{host}}`:

1. Create a Gateway named `{{gw}}` in `{{ns}}` using GatewayClass `traefik`, with one HTTP listener named `web` on port 8000 that accepts only hostname `{{host}}`.
2. Create an HTTPRoute named `{{app}}-routes` in `{{ns}}`, attached to that Gateway, for hostname `{{host}}`:
   - requests whose path starts with `/api` (for example `/api` and `/api/orders/7`) go to `{{app}}-api`;
   - requests that carry the header `X-Client: {{client}}` go to `{{app}}-api` whatever their path;
   - every other request goes to `{{app}}-web`.

Check it from your workstation, e.g. `curl -H 'Host: {{host}}' http://cp-1:30080/api/orders/7`. Do not modify the Services or the Deployments.
