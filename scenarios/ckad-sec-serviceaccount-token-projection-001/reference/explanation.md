# ServiceAccount identity and a projected token

## Approach
A ServiceAccount with `automountServiceAccountToken: false`; the Deployment sets `serviceAccountName`, adds a `projected` volume with a `serviceAccountToken` source (`audience`, `expirationSeconds: 3600`, `path: token`) and mounts it at `/var/run/tokens`. With automounting off, the default token directory is absent while the explicit projected token is present.

## What the verifier checks
The ServiceAccount fields, the pod template's service account and projected source (audience, expiration, path), a complete rollout, the pod's own output (`projected=yes`, `default=none`), and the unchanged Deployment identity, image and command.

## Why shortcuts fail
Without `automountServiceAccountToken: false` on the account the default token stays mounted; a projected token without audience is not bound to the target service; switching automounting off on the pod only does not satisfy the ServiceAccount requirement.
