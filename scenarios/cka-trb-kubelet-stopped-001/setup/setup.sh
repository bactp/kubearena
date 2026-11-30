#!/usr/bin/env bash
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
"$N" w-1 "systemctl is-enabled kubelet >/dev/null"        # the golden image has an enabled kubelet
"$N" w-1 "systemctl stop kubelet; systemctl disable kubelet >/dev/null 2>&1; systemctl mask kubelet >/dev/null 2>&1"

for i in $(seq 1 50); do
  st=$(kubectl get node w-1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')
  [ "$st" != "True" ] && exit 0
  sleep 5
done
echo "w-1 never went NotReady" >&2; exit 1
