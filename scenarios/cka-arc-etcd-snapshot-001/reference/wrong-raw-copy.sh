# Must FAIL: the live database file is copied; it has the data but is not a snapshot (no integrity hash).
@cp-1 mkdir -p /var/lib/etcd/backup
@cp-1 cp /var/lib/etcd/member/snap/db /var/lib/etcd/backup/{{name}}.db
