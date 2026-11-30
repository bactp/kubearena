# Restore etcd into a new data directory

## Approach
`etcdutl snapshot restore` builds a fresh data directory from the snapshot (a new member state with the keyspace of the snapshot). The etcd static pod mounts the host directory `/var/lib/etcd` at the same path in the container and starts with `--data-dir=/var/lib/etcd`; changing the `hostPath` of the `etcd-data` volume to `/var/lib/etcd-restored` makes the kubelet recreate etcd on the restored data, and the API server reconnects. Objects created after the snapshot (`scratch`) disappear, which proves that a restore, not a hand repair, happened.

## What the verifier checks
`ledger` and `audit` hold the snapshot's content, `scratch` is gone, the manifest uses `/var/lib/etcd-restored` (as `hostPath` or `--data-dir`), that directory contains a member, etcd reports healthy and `/readyz` is ok (all through `admin.conf` on the node, because the API is down while etcd restarts). Guards: the old `member` directory and the snapshot are untouched, and the manifest keeps its other settings.

## Why shortcuts fail
Restoring without repointing leaves the broken state; editing the objects leaves `scratch` and the old directory in use; restoring over the old directory fails the new-directory requirement.
