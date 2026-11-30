The platform now offers a custom resource, `Beacon` (API group `{{grp}}.kubearena.example`). People who hold the built-in
`view` role in a namespace can read most things there, but not Beacons: the ServiceAccounts `viewer` in namespaces
`{{ns}}` and `{{ns}}-b` (both bound to `view` in their own namespace) get `Forbidden` on them.

Arrange it so that **anyone bound to the built-in `view` role, in any namespace**, can `get`, `list` and `watch`
Beacons, without binding anybody to anything new. The built-in `view` role is an aggregated ClusterRole: extend it through its aggregation, do not edit its rules directly.

Constraints:
- Read-only: no write access to Beacons, and nothing beyond Beacons.
- Do not replace the built-in `view` role itself.
