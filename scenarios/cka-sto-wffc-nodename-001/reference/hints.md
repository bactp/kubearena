# Hints
1. `kubectl describe pvc {{app}}-data`: the claim says it waits for a first consumer. Look at the StorageClass's `volumeBindingMode`.
2. With `WaitForFirstConsumer`, the claim is provisioned on the node the **scheduler** picks for the first pod that uses it. Who placed this pod? Compare `spec.nodeName` in the Deployment with how pods are normally placed.
3. A pod with `nodeName` set skips the scheduler. Pin the pod with a node selector on the hostname label (or node affinity) instead: `kubectl patch deployment` (a JSON patch can remove `nodeName` and add `nodeSelector` in one call).
