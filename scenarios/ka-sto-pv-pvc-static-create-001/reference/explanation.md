# Static provisioning: PV, PVC and Pod

## Approach
A PV (`3Gi`, RWO, `Retain`, class `{{sc}}`, hostPath `/mnt/kubearena/{{app}}`), a PVC (`2Gi`, RWO, same class) that binds to it, and a Pod mounting the claim at `/srv/data`.

## What the verifier checks
The PV fields, the claim Bound with `spec.volumeName == {{app}}-vol`, requested size and class, and a Ready Pod that mounts the claim at `/srv/data`.

## Why shortcuts fail
A claim without a class is bound dynamically to a new volume (wrong `volumeName`); a class mismatch leaves the claim Pending; `Delete` instead of `Retain` fails the reclaim check.
