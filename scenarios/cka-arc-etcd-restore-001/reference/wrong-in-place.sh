# Must FAIL: the data is restored in place: the old member directory is replaced instead of a new directory being used.
@cp-1 etcdutl snapshot restore /var/backups/etcd/{{name}}.db --data-dir /var/tmp/etcd-tmp
@cp-1 mv /etc/kubernetes/manifests/etcd.yaml /var/tmp/etcd.yaml.off
@cp-1 sleep 25
@cp-1 rm -rf /var/lib/etcd/member && mv /var/tmp/etcd-tmp/member /var/lib/etcd/member
@cp-1 mv /var/tmp/etcd.yaml.off /etc/kubernetes/manifests/etcd.yaml
@cp-1 timeout 240 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s -n {{ns}} get configmap ledger -o jsonpath={.data.state} 2>/dev/null | grep -q "^good-"; do sleep 3; done'
