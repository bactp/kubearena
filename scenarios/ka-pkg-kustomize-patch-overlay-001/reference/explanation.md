# Canary overlay over a given base

## Approach
The overlay lists the base as a resource and sets `namespace`, `nameSuffix: -canary`, a `labels` transformer with `includeSelectors: true`, an `images` transformer that retags agnhost to 2.53 and a `replicas` entry (count 2). `kubectl apply -k` deploys the build.

## What the verifier checks
The overlay file exists; Deployment and Service `{{app}}-canary` carry the label in the pod template, the Deployment selector and the Service selector; replicas, image tag and unchanged targetPort; finished rollout and 2 ready endpoints; the three base files unchanged (sha256) and no unsuffixed Deployment or Service.

## Why shortcuts fail
Without the image transformer the base tag cannot be pulled. Labels without `includeSelectors` do not reach the pod template and selectors. Applying the base creates unsuffixed objects with one replica.

## Limit
The content of the overlay is judged by its effect in the cluster plus the existence of the file, not by its exact structure.
