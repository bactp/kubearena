# Must FAIL: an empty file is put at the expected path.
@cp-1 mkdir -p /var/lib/etcd/backup
@cp-1 touch /var/lib/etcd/backup/{{name}}.db
