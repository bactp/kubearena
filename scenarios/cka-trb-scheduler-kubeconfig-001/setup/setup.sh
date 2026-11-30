#!/usr/bin/env bash
# Control-plane fault injected on cp-1 through the platform's node exec channel. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
M=/etc/kubernetes/manifests/kube-scheduler.yaml
"$N" cp-1 "grep -q -- '- --kubeconfig=/etc/kubernetes/scheduler.conf\$' $M"      # the golden image has the usual kubeadm flag
"$N" cp-1 "sed -i 's#- --kubeconfig=/etc/kubernetes/scheduler.conf\$#- --kubeconfig=$KA_P_BADPATH#' $M"
# wait until the kubelet has restarted the scheduler and it is not ready any more
down=0
for i in $(seq 1 60); do
  r=$(kubectl -n kube-system get pod kube-scheduler-cp-1 -o jsonpath='{.status.containerStatuses[0].ready}' 2>/dev/null || true)
  if [ "$r" != "true" ]; then down=$((down + 1)); else down=0; fi
  [ "$down" -ge 3 ] && break
  sleep 5
done
[ "$down" -ge 3 ] || { echo "the scheduler never went down" >&2; exit 1; }
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create deployment "$KA_P_APP" --image=busybox:1.36.1 --replicas=2 -- sleep 3600
# both pods must exist and stay unplaced
for i in $(seq 1 30); do
  n=$(kubectl -n "$KA_P_NS" get pods --no-headers 2>/dev/null | grep -c Pending || true)
  [ "$n" -eq 2 ] && exit 0
  sleep 3
done
echo "the pods did not stay Pending" >&2; exit 1
