# Create a StatefulSet with per-pod storage

## Approach
Write a StatefulSet manifest (`kubectl explain statefulset.spec` shows the fields) with `serviceName: {{app}}`, three replicas, the container command from the task and a `volumeClaimTemplates` entry named `data` (1Gi, ReadWriteOnce). `OrderedReady` is the default pod management policy. Apply it with `kubectl apply -f` and wait for the rollout.

## What the verifier checks
The spec fields, three Ready pods, three Bound claims carrying the pod label, DNS resolution of `{{app}}-2.{{app}}.{{ns}}`, and that the Service is unchanged.

## Why shortcuts fail
`Parallel` start violates the ordering requirement; an `emptyDir` produces no claims; a Deployment with one shared claim has no stable per-pod identity or storage.
