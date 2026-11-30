# Must FAIL: the snapshot is restored into the new directory but the etcd static pod is not pointed at it, so the cluster keeps the broken state.
@cp-1 etcdutl snapshot restore /var/backups/etcd/{{name}}.db --data-dir /var/lib/etcd-restored
