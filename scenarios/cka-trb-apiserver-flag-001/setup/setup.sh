#!/usr/bin/env bash
# Control-plane fault injected on cp-1 through the platform's node exec channel. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
M=/etc/kubernetes/manifests/kube-apiserver.yaml
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap "$KA_P_APP-notes" --from-literal=owner=platform-team --from-literal=ticket="CHG-$KA_P_BADPORT"
"$N" cp-1 "grep -q -- '--etcd-servers=https://127.0.0.1:2379\$' $M"             # the golden image has the usual kubeadm flag
"$N" cp-1 "sed -i 's#--etcd-servers=https://127.0.0.1:2379\$#--etcd-servers=https://127.0.0.1:$KA_P_BADPORT#' $M"
# the kubelet recreates the pod within about 20 s; wait until the API is really gone (and stays gone)
down=0
for i in $(seq 1 60); do
  if kubectl --request-timeout=5s get --raw /readyz >/dev/null 2>&1; then down=0; else down=$((down + 1)); fi
  [ "$down" -ge 4 ] && exit 0
  sleep 5
done
echo "the API server never went down" >&2; exit 1
