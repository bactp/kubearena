# Retiring an old CRD version

## Root cause
`v1alpha1` is both served and the storage version, so clients keep using it and objects keep being written in its schema. The task is to move storage to `v1` and stop serving the old version, without dropping data.

## Approach
A CRD must have exactly one storage version, so flip both flags in one patch: `v1alpha1` `served: false` and `storage: false`, `v1` `storage: true`. Existing Tickets remain readable through `v1`; the API server converts on read (no conversion webhook is needed because the schemas are compatible). `status.storedVersions` keeps listing `v1alpha1` until the objects are rewritten, which is expected.

## What the verifier checks
`v1` is stored and served; `v1alpha1` is neither stored nor served; CRD UID, group, scope and names unchanged (the CRD is the owner of every Ticket, so a delete-and-recreate is caught).

## Why shortcuts fail
Deleting the CRD deletes every Ticket. Marking the version `deprecated` only adds a warning. Switching `served` off alone leaves the old version as the storage version and `v1` unstored.
