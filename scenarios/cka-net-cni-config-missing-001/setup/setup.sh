#!/usr/bin/env bash
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
"$N" w-1 "test -s /etc/cni/net.d/10-calico.conflist"
"$N" w-1 "rm -f /etc/cni/net.d/10-calico.conflist"
kubectl apply -f "$KA_FIXTURES/workers.yaml"

for i in $(seq 1 50); do
  st=$(kubectl get node w-1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')
  [ "$st" != "True" ] && exit 0
  sleep 5
done
echo "w-1 never went NotReady" >&2; exit 1
