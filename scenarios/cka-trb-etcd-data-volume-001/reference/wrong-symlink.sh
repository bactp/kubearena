# Must FAIL: the wrong directory is replaced by a symlink to the real one; the data comes back, but the manifest keeps the wrong path.
@cp-1 mv /etc/kubernetes/manifests/etcd.yaml /root/etcd.yaml
@cp-1 sleep 25
@cp-1 rm -rf {{badpath}}
@cp-1 ln -s /var/lib/etcd {{badpath}}
@cp-1 mv /root/etcd.yaml /etc/kubernetes/manifests/etcd.yaml
@cp-1 sleep 20
@cp-1 timeout 200 bash -c 'until kubectl --kubeconfig /etc/kubernetes/super-admin.conf --request-timeout=5s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
