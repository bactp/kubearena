# Hints
1. Two objects: a Gateway (class `traefik`, one listener) and an HTTPRoute whose `parentRefs` names the Gateway. Check `kubectl get gateway,httproute -n {{ns}}` and their `status` conditions.
2. The listener port must be one the controller serves (8000 here); the external node port 30080 is not a listener port. The listener and the route both carry the hostname.
3. Several entries in one rule's `matches` list are alternatives (OR); fields inside one match are combined (AND). Put the `/api` PathPrefix and the header match as two entries of the api rule's `matches`, and add a second rule with PathPrefix `/` for the web Service (port 80); the api Service listens on 8080.
