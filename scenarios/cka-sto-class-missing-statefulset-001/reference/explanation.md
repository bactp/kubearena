# Create the missing StorageClass

## Approach
The pods wait because their claim templates name a StorageClass that does not exist. Claim templates are immutable, so the class is created to match: `provisioner: rancher.io/local-path` (copied from `standard`), `reclaimPolicy: Retain`, `volumeBindingMode: WaitForFirstConsumer`, no default-class annotation. When it appears, the claims are provisioned as the pods get scheduled.

## What the verifier checks
The four class fields, a complete StatefulSet rollout, two Bound claims backed by two volumes of class `{{sc}}`, the StatefulSet UID, and that `standard` is unchanged.

## Why shortcuts fail
Re-creating the workload on `standard` breaks the UID guard and never creates the class. Immediate binding or a class without a dynamic provisioner fail the field or the rollout checks.
