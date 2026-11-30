# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 etcdutl snapshot status /var/backups/etcd/{{name}}.db -w table
@cp-1 etcdutl snapshot restore /var/backups/etcd/{{name}}.db --data-dir /var/lib/etcd-restored
@cp-1 sed -i 's#^\( *path: \)/var/lib/etcd$#\1/var/lib/etcd-restored#' /etc/kubernetes/manifests/etcd.yaml
@cp-1 timeout 240 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s -n {{ns}} get configmap ledger -o jsonpath={.data.state} 2>/dev/null | grep -q "^good-"; do sleep 3; done'
kubectl -n {{ns}} get configmap
