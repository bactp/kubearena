# Hints
1. A control-plane join needs everything a worker join needs (endpoint, token, CA hash) plus the cluster's shared certificates. `kubeadm` can carry those through the cluster as an encrypted Secret: see `kubeadm init phase upload-certs --help` on `cp-1`.
2. `kubeadm init phase upload-certs --upload-certs` prints a certificate key; `kubeadm token create --print-join-command` prints the base join line. On `cp-3`, run that line with sudo and add `--control-plane --certificate-key <key>`. The endpoint is the load balancer, `k8s-api:6443`.
3. If `cp-3` advertises the wrong address, pass `--apiserver-advertise-address` with its own IP. Afterwards check `kubectl get nodes` and, on `cp-1`, `etcdctl member list` (certificates under `/etc/kubernetes/pki/etcd/`).
