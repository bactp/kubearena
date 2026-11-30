# Snapshot with the node's etcd tools

## Approach
`etcdctl snapshot save` streams a consistent copy of the keyspace from the running member and appends a SHA-256 integrity trailer. On this image the tool is on the node, so the endpoint `https://127.0.0.1:2379` and the client certificates from the etcd manifest (`/etc/kubernetes/pki/etcd/ca.crt`, `server.crt`, `server.key`) are all that is needed. `etcdutl snapshot status` reads the file offline and reports `hash`, `revision`, `totalKey` and `totalSize`.

## What the verifier checks
The file is readable by `etcdutl` and has keys, its size modulo 512 is 32 (the trailer), and it contains the ConfigMap created at setup. Guards: etcd's manifest and `member` directory are untouched, etcd answers `endpoint health`, the ConfigMap is still in the API.

## Why shortcuts fail
A copy of the live bolt file has data but no trailer, an empty file is unreadable, and a snapshot saved elsewhere leaves the required path empty.
