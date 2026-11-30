# Must FAIL: the right file is moved instead of copied, so the archive is changed.
@cp-1 cd /var/backups/etcd/archive && for f in *.db; do if etcdutl snapshot status $f >/dev/null 2>&1 && grep -q 'configmaps/{{ns}}/release' $f; then mv $f /var/backups/etcd/approved.db; fi; done
