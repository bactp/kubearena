# Must FAIL: the intact but older snapshot (without the ConfigMap) is approved.
@cp-1 cd /var/backups/etcd/archive && for f in *.db; do if etcdutl snapshot status $f >/dev/null 2>&1 && ! grep -q 'configmaps/{{ns}}/release' $f; then cp $f /var/backups/etcd/approved.db; fi; done
