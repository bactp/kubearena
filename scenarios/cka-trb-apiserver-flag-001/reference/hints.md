# Hints
1. The API is gone, so look where it runs: on `cp-1` the kube-apiserver is a static pod started by the kubelet. the kubelet's journal (`sudo journalctl -u kubelet`) shows the pod being restarted, and the container's own log is under `/var/log/pods/` (look for `kube-system_kube-apiserver-*`).
2. The log complains about reaching etcd. Compare the etcd endpoint the apiserver was given with the address and port etcd really listens on (`/etc/kubernetes/manifests/etcd.yaml`, or `sudo ss -ltnp`).
3. Edit `--etcd-servers` in `/etc/kubernetes/manifests/kube-apiserver.yaml` back to `https://127.0.0.1:2379`. The kubelet notices the change and recreates the pod on its own; after a minute `kubectl get nodes` works again.
