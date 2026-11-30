#!/usr/bin/env bash
# Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap checkpoint --from-literal=state="ckpt-$KA_P_MARKER-$KA_P_NS"
kubectl -n kube-system exec etcd-cp-1 -- etcdctl version >/dev/null          # the etcd image carries etcdctl
"$N" cp-1 "! test -e /var/lib/etcd/backup"
