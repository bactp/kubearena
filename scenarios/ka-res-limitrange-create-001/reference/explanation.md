# LimitRange defaults and the restart gotcha

## Approach
A LimitRange of type `Container` with `defaultRequest` (50m / 32Mi), `default` (200m / 128Mi) and `max.cpu` 500m. It is applied at admission, so existing pods are unaffected: `kubectl rollout restart` creates new pods that receive the defaults.

## What the verifier checks
The LimitRange fields, the resources on every `{{app}}` pod, a complete rollout, and an empty `resources` block in the Deployment template.

## Why shortcuts fail
Without a restart the pods keep empty resources; `set resources` bypasses the namespace policy (no LimitRange); omitting `defaultRequest` makes Kubernetes copy the limit into the request.
