# Uninstall one release and nothing else

## Approach
`helm uninstall {{old}} -n {{ns}}` deletes the Deployment, the Service and the release Secrets of `{{old}}`. Release `{{keep}}` and the ConfigMap, which no release owns, are not part of it.

## What the verifier checks
The retired release's Deployment and Service are gone and no Secret labelled `owner=helm,name={{old}}` remains; the other release is still deployed with the same Deployment UID and replica count, a finished rollout and 2 ready endpoints; the ConfigMap `handover-notes` has the same UID and data.

## Why shortcuts fail
`--keep-history` leaves an `uninstalled` record. Deleting objects with kubectl leaves the release record. Uninstalling the wrong release removes the neighbour, which the guards detect. Deleting the namespace would take everything with it.
