#!/usr/bin/env bash
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
C=/etc/containerd/config.toml
"$N" w-1 "grep -q '^ *SystemdCgroup = true\$' $C"
"$N" w-1 "sed -i 's/^\( *SystemdCgroup = \)true\$/\1ture/' $C"
"$N" w-1 "systemctl restart containerd || true"

for i in $(seq 1 50); do
  st=$(kubectl get node w-1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')
  [ "$st" != "True" ] && exit 0
  sleep 5
done
echo "w-1 never went NotReady" >&2; exit 1
