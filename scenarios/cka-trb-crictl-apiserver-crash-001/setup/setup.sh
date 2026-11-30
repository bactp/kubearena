#!/usr/bin/env bash
# Control-plane fault injected on cp-1 through the platform's node exec channel. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
trap 'echo "setup failed at line $LINENO" >&2; "$N" cp-1 "ls /usr/local/bin; ls -d /var/backups/etcd" >&2 || true' ERR
M=/etc/kubernetes/manifests/kube-apiserver.yaml
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap notes --from-literal=ticket="CHG-$KA_P_BADNAME"
"$N" cp-1 "grep -q -- '- --client-ca-file=/etc/kubernetes/pki/ca.crt\$' $M && command -v crictl >/dev/null && command -v jq >/dev/null && ! test -e /etc/kubernetes/pki/$KA_P_BADNAME"
"$N" cp-1 "sed -i 's#- --client-ca-file=/etc/kubernetes/pki/ca.crt\$#- --client-ca-file=/etc/kubernetes/pki/$KA_P_BADNAME#' $M"
# the kubelet recreates the pod; wait until the API is gone (and stays gone)
down=0
for i in $(seq 1 60); do
  if kubectl --request-timeout=5s get --raw /readyz >/dev/null 2>&1; then down=0; else down=$((down + 1)); fi
  [ "$down" -ge 4 ] && break
  sleep 5
done
[ "$down" -ge 4 ] || { echo "the API server never went down" >&2; exit 1; }
# and a failed attempt must be on record in the runtime
"$N" cp-1 'for i in $(seq 1 60); do for id in $(crictl ps -a --name kube-apiserver --state exited -q); do c=$(crictl inspect -o json $id | jq -r .status.exitCode); [ "$c" != 0 ] && exit 0; done; sleep 3; done; exit 1'
