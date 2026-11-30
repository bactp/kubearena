# Kustomize base and prod overlay

## Approach
The base (Deployment with `busybox:1.36` and `envFrom` of the ConfigMap `{{app}}-settings`, Service, and a `configMapGenerator` with `LOG_LEVEL=debug`) is provided. Overlay `prod`: `resources: ../../base`, `namespace: {{ns}}`, `namePrefix: prod-`, `labels` with `includeSelectors`, `replicas` count 3, `images` newTag `1.36.1`, and a merging `configMapGenerator`. Preview with `kubectl kustomize`, then `kubectl apply -k`.

## What the verifier checks
Cluster state only: `prod-{{app}}` Deployment (3 replicas, image tag, labels), the Service selector, a hash-suffixed generated ConfigMap with `LOG_LEVEL=warn` referenced from the Deployment, all pods Ready as endpoints, no unprefixed copy of the base objects, and (with `node.file`) the three base files unchanged.

## Why shortcuts fail
Applying the base gives wrong names, replicas and an unpullable image; an overlay without the image transformer leaves the pods in ImagePullBackOff; without the replicas transformer there is one pod.

## Limit
The overlay files on the workstation are not inspected, only their effect in the cluster.
