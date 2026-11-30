# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 cd /var/backups/etcd/archive && for f in *.db; do echo "== $f"; etcdutl snapshot status $f -w table 2>&1 | tail -n 3; grep -c 'configmaps/{{ns}}/release' $f; done
@cp-1 cd /var/backups/etcd/archive && for f in *.db; do if etcdutl snapshot status $f >/dev/null 2>&1 && grep -q 'configmaps/{{ns}}/release' $f; then cp $f /var/backups/etcd/approved.db; fi; done
@cp-1 ls -l /var/backups/etcd
