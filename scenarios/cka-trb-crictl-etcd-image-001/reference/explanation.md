# etcd that cannot start because of an image tag

## Approach
The manifest of the etcd static pod names an image tag that is not on the node and cannot be pulled (no internet, and the tag does not exist anyway). The kubelet creates the pod sandbox but never a container: `crictl pods` shows the sandbox, `crictl ps -a` shows no etcd container, the kubelet journal reports the image pull failure, and `crictl images` lists the etcd image that is present. Setting the image back to that reference lets the kubelet start etcd on its untouched data directory; the API server reconnects.

## What the verifier checks
The manifest's image equals the etcd image that `crictl images` reports, an etcd container is running, `etcdctl endpoint health` is healthy and `/readyz` is ok (through `admin.conf` on the node, since the API is down while the fault is present). Guards: the manifest keeps its other settings, the data directory still has its `member`, the API server manifest is untouched, the marker ConfigMap survives.

## Why shortcuts fail
Removing the manifest removes etcd, another tag that is not on the node leaves the pod without a container, and wiping the data directory is caught by the data and marker guards.
