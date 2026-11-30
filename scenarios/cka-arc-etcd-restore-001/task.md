Someone ran a bad change against the cluster: in namespace `{{ns}}` the ConfigMap `ledger` was overwritten and the ConfigMap `audit` was deleted. A snapshot of etcd that was taken just before the change is on the control-plane node `cp-1` (`ssh cp-1`, you have sudo there):

    /var/backups/etcd/{{name}}.db

Bring the cluster back to the state in that snapshot by restoring it, not by editing the objects by hand:

- restore the snapshot with the node's etcd tools into the **new** data directory `/var/lib/etcd-restored` (it does not exist yet);
- change the etcd static pod so that it runs on that directory instead of `/var/lib/etcd`;
- keep the old directory `/var/lib/etcd` and the snapshot file as they are.

When you are done the API server answers again, etcd is healthy, `ledger` and `audit` are back as they were, and objects that were created after the snapshot was taken are gone.
