# Choosing the usable etcd snapshot

## Approach
The three archive files differ in two independent ways: one is intact but older than the ConfigMap, one is recent but damaged (the two meta pages of the bolt file are zeroed, so no tool can open it), and one is recent and intact. `etcdutl snapshot status` rejects the damaged file; a search for the ConfigMap's value separates the old file from the recent one. The damaged file still contains the marker text, so searching alone picks it wrongly.

## What the verifier checks
It recomputes the answer on the node (readable by etcdutl and containing the marker; exactly one file qualifies) and requires `approved.db` to be a regular file identical to it. Guards: the three archive files are byte-identical to the start, etcd's manifest is untouched, etcd is healthy and the ConfigMap is still in the API.

## Why shortcuts fail
Approving the damaged copy or the old copy fails the identity check; moving the right file changes the archive.
