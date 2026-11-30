The {{team}} team keeps the manifests of its release in the ConfigMap `release-manifests` in namespace `{{ns}}`
(keys `hpa.yaml`, `pdb.yaml`, `cronjob.yaml`, `role.yaml`). They were written for an old Kubernetes release and
some `apiVersion` values are no longer served by this cluster, so applying them would fail.

Update the ConfigMap so that every manifest uses an `apiVersion` that this cluster serves for its kind **and** that
accepts the manifest exactly as written: only the `apiVersion` line may change; keep each manifest's kind, name and
spec. The manifests do not need to be applied; only the ConfigMap is checked.
