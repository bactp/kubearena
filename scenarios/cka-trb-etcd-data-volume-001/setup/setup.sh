#!/usr/bin/env bash
# Control-plane fault injected on cp-1 through the platform's node exec channel. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
M=/etc/kubernetes/manifests/etcd.yaml
trap 'echo "setup failed at line $LINENO" >&2' ERR
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap "$KA_P_APP-notes" --from-literal=owner=platform-team --from-literal=ticket="CHG-$KA_P_TICKET"
# the golden image has the kubeadm layout: one hostPath /var/lib/etcd (volume etcd-data) and --data-dir=/var/lib/etcd
"$N" cp-1 "grep -qE '^ *path: /var/lib/etcd\$' $M && grep -q -- '--data-dir=/var/lib/etcd\$' $M && test -d /var/lib/etcd/member"
"$N" cp-1 "sed -i -E 's#^( *path: )/var/lib/etcd\$#\1$KA_P_BADPATH#' $M && grep -qE '^ *path: $KA_P_BADPATH\$' $M"
# wait until etcd runs on the empty directory and the API answers from it (the namespace is gone)
gone=0
for i in $(seq 1 90); do
  if out=$(kubectl --request-timeout=5s get namespace "$KA_P_NS" 2>&1); then gone=0
  elif echo "$out" | grep -q NotFound; then gone=$((gone + 1)); else gone=0; fi
  [ "$gone" -ge 3 ] && break
  sleep 3
done
[ "$gone" -ge 3 ] || { echo "etcd never came up on the new directory" >&2; exit 1; }
# restart the API server so that no cache of the old store survives (the candidate starts from a consistent empty view)
"$N" cp-1 "crictl stop \$(crictl ps --name kube-apiserver -q) >/dev/null"
sleep 10
for i in $(seq 1 60); do
  kubectl --request-timeout=5s get --raw /readyz >/dev/null 2>&1 && break
  sleep 3
done
kubectl --request-timeout=5s get --raw /readyz >/dev/null
