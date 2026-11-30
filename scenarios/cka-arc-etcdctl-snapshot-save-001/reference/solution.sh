# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 mkdir -p /var/backups/etcd
@cp-1 etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key snapshot save /var/backups/etcd/{{name}}.db
@cp-1 etcdutl snapshot status /var/backups/etcd/{{name}}.db -w table
