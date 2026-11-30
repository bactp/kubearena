# Failed release repaired by an upgrade

## Approach
The pods show `ErrImagePull`/`ImagePullBackOff` because the first install pinned a tag that does not exist. `helm upgrade {{rel}} ~/charts/pulse -n {{ns}} --set replicaCount={{replicas}} --set-string greeting={{greeting}}` computes the new revision from the chart defaults, so the image is the shipped one again; revision 2 becomes deployed and revision 1 stays in the history as failed.

## What the verifier checks
A deployed release Secret that is not revision 1 (exactly one deployed), replicas, greeting and the default image in the live Deployment, a completed rollout with ready endpoints, and the revision-1 release Secret unchanged (same UID).

## Why shortcuts fail
Repairing the pods with kubectl leaves the release failed. An upgrade that forgets the greeting is deployed but wrong. Uninstalling and reinstalling creates a new revision-1 Secret.
