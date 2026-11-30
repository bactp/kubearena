#!/usr/bin/env bash
# Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
trap 'echo "setup failed at line $LINENO" >&2; "$N" cp-1 "ls /usr/local/bin; ls -d /var/backups/etcd" >&2 || true' ERR
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap ledger --from-literal=state="entry-$KA_P_MARKER-$KA_P_NS"
# the golden image (v4) carries the etcd tools; there is no backup directory yet
"$N" cp-1 'command -v etcdctl >/dev/null && command -v etcdutl >/dev/null && ! test -e /var/backups/etcd'
"$N" cp-1 'etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key endpoint health'
