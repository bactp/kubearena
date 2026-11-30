# Hints
1. The node has `etcdctl` and `etcdutl` (try `etcdctl version`). `etcdctl snapshot save` talks to the running etcd, so it needs the endpoint and the TLS files etcd expects from clients. The static pod manifest `/etc/kubernetes/manifests/etcd.yaml` shows the client URL (`--listen-client-urls`) and the certificate paths under `/etc/kubernetes/pki/etcd`.
2. `etcdctl --endpoints=https://127.0.0.1:2379 --cacert=... --cert=... --key=... snapshot save <file>` (the `server` or `healthcheck-client` pair works). Create `/var/backups/etcd` first. Copying `member/snap/db` is not a snapshot.
3. To check the result, `etcdutl snapshot status <file>` reads a snapshot file offline.
