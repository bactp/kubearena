# Hints
1. Reproduce the failure with `kubectl auth can-i ... --as=system:serviceaccount:<ns>:<sa>` and read the Role with `kubectl get role -o yaml`.
2. A rule must name the API group the resource lives in (`kubectl api-resources` shows it). Compare it with the group in the Role.
3. Patch both Role rules (deployments and deployments/scale) so they use apiGroup `apps`. Re-run can-i.
