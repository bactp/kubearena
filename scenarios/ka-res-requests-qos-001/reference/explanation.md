# Pods without requests or limits are BestEffort

## Root cause
`{{app}}-worker` defines neither requests nor limits, so its pods are BestEffort: first to be evicted when a node is under pressure.

## Approach
Guaranteed QoS needs, for every container, CPU and memory requests equal to limits: `kubectl set resources deployment/{{app}}-worker --requests=cpu=50m,memory=32Mi --limits=cpu=50m,memory=32Mi`. (Setting only limits also works, because requests then default to the limits.)

## What the verifier checks
The worker rollout is complete and every worker pod has `qosClass: Guaranteed`; replicas, image and placement fields of the Deployment are unchanged.

## Why shortcuts fail
Requests lower than limits, or requests without limits, give Burstable, not Guaranteed. Leaving the Deployment untouched keeps the pods BestEffort.
