In namespace `{{ns}}`:
1. Create a PersistentVolumeClaim named `{{app}}-data` that requests `2Gi` with access mode `ReadWriteOnce` (use the default StorageClass; do not name one).
2. Create a Deployment named `{{app}}` (1 replica, label `app={{app}}`) with a single container `app`, image `busybox:1.36.1`, running
   `sh -c 'echo boot >> /data/boots.log; echo boots=$(wc -l < /data/boots.log); exec sleep 86400'`
   and exactly one volume: the claim above, mounted at `/data`.
3. When the pod is running and prints `boots=1`, delete that pod so that the Deployment creates a replacement, and wait until the replacement is Running.
   The replacement must print a number greater than 1, which proves that `/data` survived.

Write the manifests on your workstation and apply them with `kubectl apply -f`.
