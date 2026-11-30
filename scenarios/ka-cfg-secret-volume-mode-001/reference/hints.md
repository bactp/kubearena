# Hints
1. `kubectl exec deployment/{{app}} -- ls -ln /etc/creds/` shows who owns the mounted files and which mode they have, next to the user and group the container runs as (`id` inside the container).
2. The mode already grants read to the group, but the files belong to the root group and the container is not in it. Mounted volumes can be given a group through the pod's `securityContext.fsGroup`.
3. Patch the Deployment: set `securityContext.fsGroup` to the group id the pod already runs as (its `runAsGroup`). Do not make the file world-readable and do not change `runAsUser`.
