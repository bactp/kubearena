# Must FAIL: an empty placeholder file is put at the expected path.
@cp-1 mkdir -p /var/backups/etcd
@cp-1 touch /var/backups/etcd/{{name}}.db
