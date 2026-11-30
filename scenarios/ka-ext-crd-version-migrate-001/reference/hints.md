# Hints
1. `kubectl get crd tickets.{{grp}}.kubearena.example -o yaml`: each entry of `spec.versions` has `served` and `storage` flags, and `status.storedVersions` tells what the objects are stored as today.
2. Exactly one version may be the storage version, so the switch of `storage` between versions has to happen in a single update. `served: false` on the old version is the part that stops clients from using it.
3. One JSON patch on `/spec/versions`: `v1alpha1` gets `served: false` and `storage: false`, `v1` gets `storage: true`. Then list the Tickets again to confirm they are all still there.
