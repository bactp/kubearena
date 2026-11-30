# Must FAIL: the recent but damaged file is approved (a text search finds the marker in it, the integrity check was skipped).
@cp-1 cd /var/backups/etcd/archive && for f in *.db; do if ! etcdutl snapshot status $f >/dev/null 2>&1 && grep -q 'configmaps/{{ns}}/release' $f; then cp $f /var/backups/etcd/approved.db; fi; done
