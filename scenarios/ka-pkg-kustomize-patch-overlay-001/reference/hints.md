# Hints
1. `kubectl kustomize DIR` prints what a directory would apply; use it on the base and on your overlay before `kubectl apply -k`.
2. In the overlay: `resources: [../../base]`, `namespace`, `nameSuffix`, `labels` (with `includeSelectors: true`), `images` (name = the image without tag, `newTag`) and `replicas` (name = the Deployment name in the base, `count`).
3. Transformers refer to objects by their name in the base, not the suffixed one.
