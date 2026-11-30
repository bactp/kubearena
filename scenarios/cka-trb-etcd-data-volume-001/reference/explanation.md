# etcd on an empty data directory

## Approach
Nothing crashes: etcd, the API server and the kubelet run. But the API server serves an empty store: no namespaces apart from the defaults, no nodes, and not even the `kubeadm:cluster-admins` ClusterRoleBinding, so the admin kubeconfig is forbidden. That pattern points at etcd's data. In `etcd.yaml`, `--data-dir=/var/lib/etcd` is the path in the container; the `etcd-data` volume behind it mounts the host directory `{{badpath}}`, which etcd initialised as a new, empty member. The original data is untouched in `/var/lib/etcd`. Setting the volume's `hostPath.path` back to `/var/lib/etcd` makes the kubelet recreate etcd on the original data; restarting the API server container then drops anything it cached from the empty store.

## What the verifier checks
The `etcd-data` volume mounts `/var/lib/etcd` at `/var/lib/etcd`; the API is ready; the ConfigMap `{{app}}-notes` with its original ticket is served by the API and present in etcd; the admin kubeconfig is authorised again; node `cp-1` is Ready. Guards: etcd's flags unchanged, `/var/lib/etcd` a real directory with its member data, the API server manifest unchanged.

## Why shortcuts fail
Recreating the namespace and ConfigMap by hand cannot reproduce the original content. A symlink from `{{badpath}}` to `/var/lib/etcd` brings the data back but leaves the manifest wrong. Copying the empty member over `/var/lib/etcd` before fixing the path destroys the original store.
