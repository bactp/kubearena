# Hints
1. `kubectl -n {{ns}} get httproute {{app}} -o yaml` shows a `status.parents` entry with conditions and reasons. Read why the route is not accepted, then look at the Gateway's listener (`kubectl -n {{gwns}} get gateway shared -o yaml`).
2. The listener only admits routes from its own namespace. The platform team wants it to admit routes from namespaces that carry a label, not from all namespaces.
3. Set the listener's `allowedRoutes.namespaces` to `from: Selector` with `matchLabels: {gateway-access: shared}`, and label namespace `{{ns}}` with `gateway-access=shared`.
