# Rejoining a control-plane node

## Approach
In a stacked-etcd HA control plane every control-plane node runs an API server and an etcd member, and all of them share the cluster CA, the front-proxy CA, the service-account keys and the etcd CA. `kubeadm` distributes those through the `kubeadm-certs` Secret, encrypted with a certificate key and deleted after two hours. With the Secret and every token gone, the steps on `cp-1` are `kubeadm init phase upload-certs --upload-certs` (prints a new key) and `kubeadm token create --print-join-command`. On `cp-3` the printed line plus `--control-plane --certificate-key <key>` makes it add a new etcd member and start its static pods.

## What the verifier checks
Node `cp-3` is Ready with the control-plane role, `etcdctl member list` on `cp-1` shows three started members `cp-1 cp-2 cp-3`, the API server on `cp-3` answers `/readyz`, and kubelet is enabled on `cp-3`. Guards: no bootstrap token without expiry, the cluster and etcd CAs on `cp-1` unchanged, the workload still has two ready replicas.

## Why shortcuts fail
Joining without `--control-plane` gives a worker: no etcd member and no API server. Uploading certificates and creating a token without running the join leaves etcd at two members. A token with `--ttl 0` works but leaves a credential that never expires.
