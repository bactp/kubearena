#!/usr/bin/env bash
# Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*. LAYOUT: role of snap-a/b/c (1 old but intact, 2 recent but damaged, 3 recent and intact).
set -euo pipefail
N="$KA_NODE_EXEC"
trap 'echo "setup failed at line $LINENO" >&2; "$N" cp-1 "ls /usr/local/bin; ls -d /var/backups/etcd" >&2 || true' ERR
EP='--endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key'
kubectl create namespace "$KA_P_NS"
"$N" cp-1 'command -v etcdctl >/dev/null && command -v etcdutl >/dev/null && ! test -e /var/backups/etcd'
"$N" cp-1 "mkdir -p /var/backups/etcd/archive /var/tmp/ka-fixture && etcdctl $EP snapshot save /var/tmp/ka-fixture/old.db"
kubectl -n "$KA_P_NS" create configmap release --from-literal=state="rel-$KA_P_MARKER-$KA_P_NS"
"$N" cp-1 "etcdctl $EP snapshot save /var/tmp/ka-fixture/new.db"
# the damaged copy: the first two pages of the bolt file (both meta pages) are wiped
"$N" cp-1 "cp /var/tmp/ka-fixture/new.db /var/tmp/ka-fixture/bad.db && dd if=/dev/zero of=/var/tmp/ka-fixture/bad.db bs=4096 count=2 conv=notrunc 2>/dev/null"
"$N" cp-1 "LAYOUT='$KA_P_LAYOUT' PAT='configmaps/$KA_P_NS/release' bash -s" <<'EOF'
set -euo pipefail
F=/var/tmp/ka-fixture; A=/var/backups/etcd/archive
i=0
for n in a b c; do
  role=${LAYOUT:$i:1}; i=$((i + 1))
  case $role in 1) src=old;; 2) src=bad;; 3) src=new;; esac
  cp "$F/$src.db" "$A/snap-$n.db"
done
chmod 600 "$A"/*.db
rm -rf "$F"
# exactly one of the three is intact and contains the ConfigMap; the damaged one still contains the text
good=0; txt=0
for f in "$A"/*.db; do
  if etcdutl snapshot status "$f" >/dev/null 2>&1; then
    if grep -q "$PAT" "$f"; then good=$((good + 1)); fi
  fi
  if grep -q "$PAT" "$f"; then txt=$((txt + 1)); fi
done
[ "$good" = 1 ] && [ "$txt" = 2 ]
EOF
