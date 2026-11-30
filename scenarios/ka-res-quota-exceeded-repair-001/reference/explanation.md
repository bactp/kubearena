# Pods rejected by a ResourceQuota

## Root cause
The namespace quota caps the sum of CPU requests (500m), memory requests (512Mi), CPU limits (1) and memory limits (1Gi). Each pod of `{{app}}` requests 600m CPU, which is more than the entire request quota, and has a 2Gi memory limit, which is more than the entire limit quota. The API server therefore rejects every pod the ReplicaSet tries to create (`exceeded quota: compute`), and the Deployment stays at 0/4 with no pod to debug.

## Approach
`kubectl describe deployment` / `kubectl get events` show the `FailedCreate` message; `kubectl describe resourcequota compute` shows hard limits and current use. Fixing only the CPU leaves the memory limit over the quota, so both must change. Choose per-pod numbers such that 4 x request <= requests quota and 4 x limit <= limits quota, e.g. `kubectl set resources deployment/{{app}} --requests=cpu=100m,memory=64Mi --limits=cpu=200m,memory=128Mi`.

## What the verifier checks
The Deployment rollout is complete and 4 pods are Running; the ResourceQuota (UID and `.spec.hard`) is unchanged; the Deployment still has 4 replicas.

## Why shortcuts fail
Raising or deleting the quota makes the pods start but violates the quota guard. Fixing only the CPU leaves the pods rejected.
