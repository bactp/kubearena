#!/usr/bin/env bash
# Control-plane fault injected on cp-1 through the platform's node exec channel. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
M=/etc/kubernetes/manifests/kube-controller-manager.yaml
"$N" cp-1 "grep -q -- '^ *- kube-controller-manager\$' $M"      # the golden image has the usual kubeadm manifest
"$N" cp-1 "sed -i 's#^\\( *\\)- kube-controller-manager\$#&\\n\\1- --controllers=*,-replicaset#' $M"
"$N" cp-1 "grep -q -- '- --controllers=\*,-replicaset\$' $M"
# wait until the restarted pod carries the flag and is ready again
ok=0
for i in $(seq 1 60); do
  c=$(kubectl -n kube-system get pod kube-controller-manager-cp-1 -o jsonpath='{.spec.containers[0].command}' 2>/dev/null || true)
  r=$(kubectl -n kube-system get pod kube-controller-manager-cp-1 -o jsonpath='{.status.containerStatuses[0].ready}' 2>/dev/null || true)
  if echo "$c" | grep -q -- '-replicaset' && [ "$r" = "true" ]; then ok=$((ok + 1)); else ok=0; fi
  [ "$ok" -ge 2 ] && break
  sleep 5
done
[ "$ok" -ge 2 ] || { echo "the controller manager did not restart with the flag" >&2; exit 1; }
sleep 15
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create deployment "$KA_P_APP" --image=busybox:1.36.1 --replicas=2 -- sleep 3600
sleep 30
rs=$(kubectl -n "$KA_P_NS" get rs --no-headers | wc -l)
pods=$(kubectl -n "$KA_P_NS" get pods --no-headers | wc -l)
[ "$rs" -ge 1 ] && [ "$pods" -eq 0 ] || { echo "unexpected state: rs=$rs pods=$pods" >&2; exit 1; }
