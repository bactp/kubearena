Prepare storage for the `{{app}}` application, statically, with manifests you write on your workstation.

1. A PersistentVolume named `{{app}}-vol`: capacity `3Gi`, access mode `ReadWriteOnce`, reclaim policy `Retain`, `storageClassName: {{sc}}`,
   backed by the node directory `/mnt/kubearena/{{app}}` (hostPath, created if missing).
2. In namespace `{{ns}}`, a PersistentVolumeClaim named `{{app}}-claim` that requests `2Gi`, `ReadWriteOnce`, class `{{sc}}`. It must bind to `{{app}}-vol`.
3. In the same namespace, a Pod named `{{app}}` (container `app`, image `busybox:1.36.1`, running `sh -c 'echo up > /srv/data/state; exec sleep 86400'`)
   that mounts the claim at `/srv/data`.

The Pod must be Ready.
