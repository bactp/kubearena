# Kustomize overlay with targeted patches

## Approach
The overlay's `kustomization.yaml` lists `../../base` under `resources` and sets `namespace` and `nameSuffix: -stg`. `labels` with `includeSelectors: false` and `includeTemplates: true` adds `tier=staging` to objects and pod templates only. One `patches` entry has a `target`: a strategic-merge patch (container `worker`: env, requests, limits) for the worker Deployment. Applied with `kubectl apply -k`.

## What the verifier checks
Live objects (suffixed names, label placement, selectors without `tier`, worker-only container changes, rollouts, one endpoint), that the unsuffixed base objects were not deployed, and with `node.file` that the four base files on the workstation are unchanged.

## Why shortcuts fail
`commonLabels` pollutes selectors, a patch without a precise `target` also changes the web Deployment, and editing the base file (for the worker change) trips the file guard.
