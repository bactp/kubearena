# Complete an HPA

## Approach
The HPA already targets the Deployment with a CPU `Utilization` metric and the right bounds. Add `spec.behavior.scaleDown` with `stabilizationWindowSeconds: {{win}}` and a policy `{type: Pods, value: 1, periodSeconds: 60}`, and give the container a CPU request (`kubectl set resources`), otherwise a utilisation target cannot be computed.

## What the verifier checks
The scale-down behavior, the CPU request, that the target, bounds and single CPU metric are unchanged, and the UIDs of the HPA and Deployment (repaired in place).
**Spec-only**: no metrics-server exists, so actual scaling and the `ScalingActive` condition are not tested.

## Why shortcuts fail
Leaving out the behavior section or the CPU request, or re-creating the HPA with `kubectl autoscale` (which has no flags for behavior and changes the UID) each fail a check.
