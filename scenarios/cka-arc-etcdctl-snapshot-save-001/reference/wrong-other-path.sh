# Must FAIL: a genuine snapshot is saved, but under /tmp instead of the requested path, so nothing exists at the required file.
@cp-1 etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key snapshot save /tmp/{{name}}.db
