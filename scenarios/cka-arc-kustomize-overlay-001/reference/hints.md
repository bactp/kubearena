# Hints
1. Look at the base first: `cat ~/kustomize/base/*.yaml`. The overlay is a single `kustomization.yaml` in `~/kustomize/overlays/prod` with `resources: [../../base]`.
2. `kubectl kustomize DIR` prints what would be applied. Use it before `kubectl apply -k DIR`.
3. In the overlay the transformer fields are `namespace`, `namePrefix`, `labels` (with `includeSelectors: true`), `replicas`, `images` and a `configMapGenerator` entry with `behavior: merge`. Refer to base objects by their base name.
4. The generated ConfigMap name carries a hash suffix; the Deployment's `envFrom` reference is rewritten to match when it is declared in the base.
