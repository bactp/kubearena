# Hints
1. `kubectl describe pvc -n <ns>` and `kubectl describe pod` say what is missing. The name is written in the StatefulSet's `volumeClaimTemplates`, which a StatefulSet does not let you change.
2. `kubectl get storageclass standard -o yaml` shows how an existing class is written. Reuse its `provisioner`, then set `reclaimPolicy` and `volumeBindingMode` as the task describes.
3. Write a StorageClass manifest with `metadata.name` equal to the missing class, apply it, and watch `kubectl get pvc,pods -n <ns>`: once the pods are scheduled the claims bind.
