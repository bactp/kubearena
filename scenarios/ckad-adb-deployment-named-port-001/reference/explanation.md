# Create a Deployment that fits an existing Service and coexists with an old ReplicaSet

## Approach
The Service `{{app}}` selects `app={{app}},track=stable` and targets the port *named* `{{portname}}`. The Deployment's pod template must carry both labels and declare `containerPort: {{port}}` with that name; an unnamed port leaves the Service without endpoints. The orphan ReplicaSet `{{app}}-v1` carries `app={{app}},track=legacy`: a Deployment whose selector is only `app={{app}}` (the default of `kubectl create deployment`) adopts it as an old revision and scales it to zero. Selecting on `track=stable` as well keeps the two apart. The rollout policy is `maxUnavailable: 0`, `maxSurge: 1`, `minReadySeconds: {{minready}}`, `revisionHistoryLimit: {{history}}`.

## What the verifier checks
The rollout is complete with 3 replicas of the agnhost image; the Service has 3 ready endpoints on port {{port}}; five requests to `/hostname` through the Service return the name of a Deployment pod; the port name and the four rollout fields. Guards: the ReplicaSet `{{app}}-v1` has the same UID, no owner, the same replicas and labels, and 2 ready pods; the Service's selector and ports are unchanged.

## Why shortcuts fail
A selector of `app={{app}}` alone silently scales the legacy pods away (guard). Leaving the port unnamed gives no endpoints. Changing the Service to a numeric targetPort makes traffic flow but violates the Service guard.
