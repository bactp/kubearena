# Ephemeral state volume instead of the provided claim

## Root cause
The pod template's `state` volume is an `emptyDir`, which is deleted with its pod, so `boots.log` restarts empty after every replacement. The namespace already has a bound claim, `{{app}}-store`, prepared for this data.

## Approach
Patch the Deployment: replace the `state` volume with `persistentVolumeClaim: {claimName: {{app}}-store}` and give the mount `subPath: journal`, so that the application sees only that directory of the claim. The rollout replaces the pod; every later pod appends to the same file.

## What the verifier checks
The Deployment's `state` volume is the claim, the mount path is unchanged and uses subPath `journal`, the rollout is complete; the claim and the volume (UID, spec) and the container image and command are unchanged.

## Why shortcuts fail
A `hostPath` volume is not the provided claim. Mounting the claim without the subPath exposes the entire volume.
