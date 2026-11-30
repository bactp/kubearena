# Hints
1. `kubectl run NAME --image=busybox:1.36.1 --dry-run=client -o yaml -- sh -c '...'` gives a Pod skeleton. Init containers go under `spec.initContainers`.
2. Containers do not share a filesystem. What gives two containers of one Pod a common directory?
3. Declare the volume once under `spec.volumes` and mount it in each container with `volumeMounts`.
4. `kubectl describe pod` shows the init container state; `kubectl logs POD -c CONTAINER` reads one container.
