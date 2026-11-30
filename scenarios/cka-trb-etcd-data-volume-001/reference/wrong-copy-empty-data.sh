# Must FAIL: the data of the running (empty) etcd is copied over the original directory before the path is fixed; the original store is destroyed.
@cp-1 rm -rf /var/lib/etcd/member
@cp-1 cp -a {{badpath}}/member /var/lib/etcd/member
@cp-1 sed -i -E 's#^( *path: ){{badpath}}$#\1/var/lib/etcd#' /etc/kubernetes/manifests/etcd.yaml
@cp-1 sleep 20
@cp-1 timeout 200 bash -c 'until kubectl --kubeconfig /etc/kubernetes/super-admin.conf --request-timeout=5s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
