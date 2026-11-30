# Hints
1. `kubectl create` cannot create a PersistentVolumeClaim. Write a manifest: `apiVersion: v1`, `kind: PersistentVolumeClaim`.
2. Generate a Deployment skeleton with `kubectl create deployment ... --dry-run=client -o yaml`, then add the `volumes` and `volumeMounts` sections in vim.
3. Leave `storageClassName` out to get the default class. The claim binds when the first pod that uses it is scheduled.
4. Delete the pod (not the Deployment) to get a replacement, then read its log with `kubectl logs`.
