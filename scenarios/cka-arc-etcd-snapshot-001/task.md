The cluster is about to go through a risky change, and an etcd backup is required first. On the control-plane node `cp-1` (`ssh cp-1`, you have sudo there) save a snapshot of the cluster's etcd to the file

    /var/lib/etcd/backup/{{name}}.db

(the directory may not exist yet). It must be a real etcd snapshot taken now, so it has to contain the ConfigMap `checkpoint` of namespace `{{ns}}`.

Notes: `etcdctl` and `etcdutl` are installed on `cp-1`, and the etcd static pod `etcd-cp-1` in `kube-system` has them too; if you use the pod's, remember that `/var/lib/etcd` is the one host directory that the etcd container shares with the node. etcd's client certificates are under `/etc/kubernetes/pki/etcd`. Do not change etcd's manifest or data; the cluster has to stay healthy.
