# Hints
1. A text search (`grep`) only tells you that the words are somewhere in a file; it does not tell you that the file is a valid snapshot. Ask the tool: `etcdutl snapshot status <file>` reads a snapshot and fails on a damaged one.
2. Run `etcdutl snapshot status` on all three files (`-w table` is easy to read; look at the exit code and at `TOTAL KEYS`). One of them cannot be read at all.
3. Of the two readable files only one contains the ConfigMap `release` of the namespace (search it with `grep -c` for the text `configmaps/<namespace>/release`, which is how etcd keys that object). Copy that one with `cp` to `/var/backups/etcd/approved.db`; do not move it.
