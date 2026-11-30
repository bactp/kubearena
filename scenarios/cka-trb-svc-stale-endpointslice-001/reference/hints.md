# Hints
1. `kubectl describe service {{app}}` shows the selector and the endpoints the Service uses. Does it have either?
2. A Service without a selector gets no endpoints from Kubernetes. Compare with the labels of the Deployment's pods (`kubectl get pods --show-labels`).
3. Give the Service a selector that matches the Deployment's pods (`kubectl patch service`); the EndpointSlice controller then creates the endpoints and keeps them up to date.
