# Hints
1. A StatefulSet cannot be created with `kubectl create`. Write the YAML with vim; the API documentation is available through `kubectl explain statefulset.spec`.
2. `spec.serviceName` must name the headless Service. The default `podManagementPolicy` already starts pods in order.
3. Per-pod storage comes from `spec.volumeClaimTemplates`, not from `spec.template.spec.volumes`. Mount the template by its name.
4. `kubectl -n {{ns}} get pvc` should show three claims named like `data-{{app}}-0`.
