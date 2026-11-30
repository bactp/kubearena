# Hints
1. A policy only isolates the pods its `podSelector` selects. Which pods must be isolated to make `front` unreachable from `api`?
2. An empty `podSelector: {}` selects every pod in the namespace. A policy with `policyTypes: [Ingress]` and no `ingress` rules denies all incoming traffic.
3. Add one allow policy per permitted flow: select the destination tier, and allow `from` a `podSelector` for the source tier on the container port.
4. NetworkPolicy ports refer to the container port, not the Service port.
