# Hints
1. Pod-level settings go under `spec.template.spec.securityContext`, container-level ones under `containers[].securityContext`. `kubectl explain pod.spec.securityContext` and `kubectl explain pod.spec.containers.securityContext` list what exists where; `fsGroup` and `supplementalGroups` are pod-level only.
2. `runAsNonRoot: true` only checks; the kubelet refuses an image whose user is root. You also need `runAsUser` (and `runAsGroup`).
3. Capabilities are `capabilities: {drop: [ALL], add: [NET_BIND_SERVICE]}`. After the rollout, read the container's log with `kubectl logs deployment/<name>`.
