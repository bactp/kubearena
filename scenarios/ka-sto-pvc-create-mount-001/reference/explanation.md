# PVC creation and mounting

## Approach
Apply a PVC (`2Gi`, `ReadWriteOnce`, no `storageClassName`) and a Deployment whose pod template has one volume `persistentVolumeClaim.claimName: {{app}}-data` mounted at `/data`. After the first pod prints `boots=1`, delete it; the replacement appends a second line and prints `boots=2`.

## What the verifier checks
Claim Bound with the requested size and mode, the Deployment mounts the claim at `/data` without a hostPath, the rollout is complete, and a pod log line `boots=N` with N >= 2.

## Why shortcuts fail
With `emptyDir` or `hostPath` the claim is never used (stays Pending, volume is not the claim); skipping the pod replacement leaves only `boots=1`.
