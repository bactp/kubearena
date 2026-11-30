On the control-plane node `cp-1` (`ssh cp-1`, you have sudo there) the directory `/var/backups/etcd/archive` holds three files, `snap-a.db`, `snap-b.db` and `snap-c.db`, that were all sold as "etcd snapshots of this cluster". The cluster is going to be rebuilt from one of them, so the right one has to be picked now. It must fulfil both conditions:

- it is an intact etcd snapshot (it can be read, its integrity check passes), and
- it was taken after the ConfigMap `release` of namespace `{{ns}}` was created, i.e. it contains that ConfigMap.

Exactly one of the three files satisfies both. Copy it, unchanged, to `/var/backups/etcd/approved.db`. Do not modify, move or delete anything in the archive, and do not touch etcd itself. The node has `etcdctl` and `etcdutl`.
