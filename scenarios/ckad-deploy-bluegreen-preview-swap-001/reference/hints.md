# Hints
1. `kubectl get pods --show-labels` and `kubectl get service -o wide` show which slot each Service selects today.
2. A Service follows its selector. Point `{{app}}` at `slot=green` and `{{app}}-preview` at `slot=blue` (`kubectl patch` or `kubectl edit`; do not delete the Services).
3. Check with `kubectl get endpointslices` or by calling both Services from a pod.
