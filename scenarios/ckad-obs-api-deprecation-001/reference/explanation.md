# Migrating removed API versions

## Approach
Find what the cluster serves: `kubectl api-versions` (lists group/versions) and `kubectl api-resources` (kind -> API version). For the four kinds the stable versions are
`autoscaling/v2`, `policy/v1`, `batch/v1` and `rbac.authorization.k8s.io/v1`. The old betas were removed in earlier releases. Rewrite the four manifests inside the ConfigMap (one merge patch can carry all four keys).

## What the verifier checks
**Data-only check** (the manifests are not applied): each key has the expected `apiVersion:` line and still the original `kind:` line. For `PodDisruptionBudget`, `CronJob` and `Role` the manifests are otherwise valid in the new version. The HPA carries `spec.metrics`, which exists in `autoscaling/v2` but not in `autoscaling/v1`, so v2 is the only served version that accepts it unchanged; the verifier also checks that the HPA keeps its `averageUtilization: 70` target.

## Why shortcuts fail
Migrating only some keys fails the per-key checks. `autoscaling/v1` is served and stable, but it has no `spec.metrics` (applying the manifest would fail with an unknown field), so it fails the HPA check; deleting a manifest or its metric trips the guards.
