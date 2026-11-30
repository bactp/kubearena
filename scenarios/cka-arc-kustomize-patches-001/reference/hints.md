# Hints
1. Build the overlay directory with a `kustomization.yaml` whose `resources` points at `../../base`, and check your result with `kubectl kustomize ~/kustomize-lab/overlays/staging` before applying with `kubectl apply -k`.
2. `commonLabels` adds labels to selectors as well. The `labels` field has `pairs`, `includeSelectors` and `includeTemplates` options. Use the `patches` field with a `target` to change one object: a strategic-merge patch for the worker's container.
3. A patch refers to the object by its name in the base (before the suffix is added). `namespace` and `nameSuffix` are plain fields of the overlay's kustomization.
