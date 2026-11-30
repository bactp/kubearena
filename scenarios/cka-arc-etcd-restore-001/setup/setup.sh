#!/usr/bin/env bash
# Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
trap 'echo "setup failed at line $LINENO" >&2; "$N" cp-1 "ls /usr/local/bin; ls -d /var/backups/etcd" >&2 || true' ERR
EP='--endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key'
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap ledger --from-literal=state="good-$KA_P_MARKER-$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap audit --from-literal=owner="$KA_P_MARKER"
"$N" cp-1 'command -v etcdutl >/dev/null && ! test -e /var/lib/etcd-restored && ! test -e /var/backups/etcd'
"$N" cp-1 "mkdir -p /var/backups/etcd && etcdctl $EP snapshot save /var/backups/etcd/$KA_P_NAME.db && etcdutl snapshot status /var/backups/etcd/$KA_P_NAME.db >/dev/null"
# the bad change, and an object that exists only after the snapshot
kubectl -n "$KA_P_NS" patch configmap ledger --type merge -p "{\"data\":{\"state\":\"broken-$KA_P_MARKER\"}}"
kubectl -n "$KA_P_NS" delete configmap audit
kubectl -n "$KA_P_NS" create configmap scratch --from-literal=note=after-snapshot
