# Hints
1. `kubectl get hpa <name> -o yaml` shows the existing object; its API version is `autoscaling/v2`, which has a `behavior` field.
2. `kubectl edit hpa <name>` works, or save the YAML, change it and `kubectl replace -f`. `spec.behavior.scaleDown` holds `stabilizationWindowSeconds` and `policies`.
3. A policy has `type: Pods`, `value`, `periodSeconds`. For the CPU request use `kubectl set resources deployment/<name> --requests=cpu=100m`.
