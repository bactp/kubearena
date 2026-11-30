The control-plane node `cp-1` (`ssh cp-1`, you have sudo there) is about to be changed in a way that cannot be undone from the API, so an etcd backup is needed first. The node has the etcd command-line tools installed (`etcdctl` and `etcdutl`).

Save a snapshot of the live etcd to the file

    /var/backups/etcd/{{name}}.db

(the directory does not exist yet). It must be a real snapshot taken now: it has to contain the ConfigMap `ledger` of namespace `{{ns}}`.

Do not change etcd's manifest or its data directory; the cluster has to stay healthy.
