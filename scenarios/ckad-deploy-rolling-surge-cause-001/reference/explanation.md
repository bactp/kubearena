# Zero-downtime rolling update with a recorded cause

## Approach
1. Patch `spec.strategy.rollingUpdate` to `maxUnavailable: 0` and `maxSurge: {{surge}}`. The strategy is not part of the pod template, so this does not start a rollout. (Setting `maxUnavailable: 0` while `maxSurge` is still 0 is rejected by the API.)
2. `kubectl annotate deployment {{app}} kubernetes.io/change-cause='{{cause}}'`. The Deployment controller copies this annotation to the ReplicaSet of the current revision, and `rollout history` reads it from there.
3. `kubectl set env deployment/{{app}} RELEASE={{v2}}` starts the single rollout (revision 2); wait with `rollout status`.

## What the verifier checks
- Six requests through the Service all return `{{v2}}`; the rollout is complete.
- `maxUnavailable` is 0 and `maxSurge` is {{surge}}.
- The Deployment is at revision 2 with exactly two ReplicaSets, and a ReplicaSet carries the change cause (on the ReplicaSet or in its pod template; `rollout history` shows both).
- Guards: Deployment not re-created; replicas, selector, image, command, probe and Service unchanged.

## Why shortcuts fail
- Rolling out without touching the strategy keeps the half-down update.
- Rolling out first and then restarting to apply the new strategy is two rollouts (revision 3).
- `maxUnavailable: 1` still lets availability drop during an update.
- Two separate template edits (or a fix-up after a mistake) produce revision 3.
