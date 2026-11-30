# Upgrade a release and keep its values

## Approach
`helm get values` shows `service.port`, `greeting` and `region` from the first install. `helm upgrade {{rel}} ~/charts/pulse -n {{ns}} --reuse-values --set replicaCount={{replicas}}` makes revision 2 with the old settings plus the new replica count (`--reset-then-reuse-values` is the other flag that keeps them).

## What the verifier checks
A deployed release Secret that is not revision 1 and a superseded revision 1, the replica count and a completed rollout with ready endpoints, the three first-install settings in the live objects, the revision-1 release Secret unchanged (same UID), and the chart files unchanged.

## Why shortcuts fail
A plain `helm upgrade --set replicaCount=N` is a valid new revision but resets the other values to the defaults. Scaling with kubectl leaves the release at revision 1 and creates drift. Uninstall and reinstall replaces the revision-1 Secret and drops the settings.
