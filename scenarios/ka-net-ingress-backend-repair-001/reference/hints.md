# Hints
1. `kubectl describe ingress {{app}}` lists the backend it resolved and flags what it cannot find. Compare with `kubectl get service {{app}} -o yaml` and with `kubectl get ingressclass`.
2. Three fields are wrong: the Service name, the way the port is referenced (the Service names its port, use that name under `backend.service.port`), and `spec.ingressClassName`.
3. Use one JSON patch on the existing Ingress: replace `/spec/ingressClassName` and replace `/spec/rules/0/http/paths/0/backend/service` with the Service name and `port: {name: http}`. A `port.number` and a `port.name` cannot both be set.
