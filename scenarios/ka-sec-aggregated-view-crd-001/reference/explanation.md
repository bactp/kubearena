# Extending a built-in role through aggregation

## Root cause
The CRD was installed after the built-in `view` role was defined, so `view` has no rule for it. Granting access per namespace (Roles, RoleBindings) or per subject (ClusterRoleBindings) does not scale and does not help the next person who gets `view`.

## Approach
`view` is an aggregated ClusterRole: its rules are the union of all ClusterRoles labelled `rbac.authorization.k8s.io/aggregate-to-view: "true"`. Create a ClusterRole that allows `get`, `list`, `watch` on `beacons.{{grp}}.kubearena.example` and add that label. The aggregation controller copies the rule into `view`, and every subject that has `view` anywhere gains read access.

## What the verifier checks
`view` now contains a rule for `beacons`; both ServiceAccounts can get and list Beacons in their own namespace; they cannot create or delete Beacons, create pods or read Secrets; the `view` role still has its aggregationRule.

## Why shortcuts fail
A Role in one namespace misses the other namespace and leaves `view` unchanged. cluster-admin bindings fail the least-privilege checks. A hand-bound ClusterRole helps only the subjects named in the binding and leaves `view` unchanged.
