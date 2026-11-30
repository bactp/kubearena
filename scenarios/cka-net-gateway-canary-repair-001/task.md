The platform team runs a shared Gateway `shared` in namespace `{{gwns}}` (GatewayClass `traefik`). Its HTTP listener serves hosts `*.{{domain}}` on port 8000, which is reachable from outside as node port **30080** on any node.

The `{{app}}` team owns namespace `{{ns}}` and its HTTPRoute `{{app}}`. It should publish `{{app}}.{{domain}}` through that Gateway as a canary release: about **80 %** of requests to Service `{{app}}-stable` and about **20 %** to Service `{{app}}-canary`. The route is correct, but right now every request gets 404 because the Gateway does not admit it:

    curl -H 'Host: {{app}}.{{domain}}' http://cp-1:30080/

Make the canary release work as described. Rules from the platform team:
- The Gateway must admit routes only from namespaces that carry the label `gateway-access=shared` (do not open it to all namespaces, and do not move the route into `{{gwns}}`).
- Keep the listener's name, port, protocol and hostname.
- Do not modify the HTTPRoute, the Services or the Deployments.
