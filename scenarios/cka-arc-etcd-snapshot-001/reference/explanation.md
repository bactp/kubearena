# Snapshot of a stacked etcd

## Approach
In a kubeadm cluster etcd runs as the static pod `etcd-cp-1`; its image has `etcdctl` and `etcdutl` (the golden image also installs them on the node, so `sudo etcdctl ...` on `cp-1` works the same way). The pod mounts `/etc/kubernetes/pki/etcd` and the data directory `/var/lib/etcd` from the host. `kubectl exec` runs `etcdctl snapshot save` against `https://127.0.0.1:2379` with the CA and the server certificate pair; saving into `/var/lib/etcd/backup/` puts the file on the node, where it can be copied away.

## What the verifier checks
On `cp-1`: `etcdutl snapshot status` reads the file and reports keys; its size modulo 512 is 32, which is the SHA-256 trailer that `snapshot save` appends and a plain copy of the database does not have; the file contains the checkpoint marker created before the task. Guards: etcd's manifest and `member` directory are untouched, etcd reports healthy, and the ConfigMap is still in the API.

## Why shortcuts fail
An empty file is not readable. Copying `member/snap/db` yields a file with data but without the trailer. A snapshot saved to `/tmp` stays inside the container.
