Namespace `{{ns}}` contains a headless Service `{{app}}` that selects pods labelled `app={{app}}`.
Create a StatefulSet named `{{app}}` in that namespace. Write its manifest on your workstation and apply it with `kubectl apply -f`.

Requirements:
- 3 replicas, governed by the Service `{{app}}`. Pods must be started one at a time, in order (each must be Ready before the next is created).
- Pods carry the label `app={{app}}`.
- One container named `server`, image `busybox:1.36.1`, running
  `sh -c 'hostname > /data/id; mkdir -p /srv; hostname > /srv/index.html; exec httpd -f -p {{port}} -h /srv'`
- Every pod owns a separate 1Gi ReadWriteOnce volume (default StorageClass) named `data`, mounted at `/data`.

When you are done all three pods must be Ready and each must be resolvable as `{{app}}-N.{{app}}.{{ns}}.svc.cluster.local`.
Do not modify the Service.
