#!/usr/bin/env bash
set -euo pipefail
N="$KA_NODE_EXEC"
CFG=/var/lib/kubelet/config.yaml
kubectl create namespace "$KA_P_NS"
"$N" w-1 "! grep -q '^maxPods:' $CFG"
c=$(kubectl get pods -A --field-selector spec.nodeName=w-1 --no-headers | wc -l)
lim=$((c + 3))
"$N" w-1 "printf 'maxPods: $lim\n' >> $CFG && systemctl restart kubelet"
for i in $(seq 1 40); do
  [ "$(kubectl get node w-1 -o jsonpath='{.status.allocatable.pods}')" = "$lim" ] && break
  sleep 3
done
[ "$(kubectl get node w-1 -o jsonpath='{.status.allocatable.pods}')" = "$lim" ] || { echo "allocatable pods never changed" >&2; exit 1; }
kubectl wait --for=condition=Ready node/w-1 --timeout=90s
kubectl apply -f "$KA_FIXTURES/workers.yaml"
sleep 15
