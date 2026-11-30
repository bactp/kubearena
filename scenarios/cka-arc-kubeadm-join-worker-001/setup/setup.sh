#!/usr/bin/env bash
# Takes w-1 out of the cluster. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create deployment "$KA_P_APP" --image=busybox:1.36.1 --replicas=1 -- sleep 3600
kubectl -n "$KA_P_NS" patch deployment "$KA_P_APP" --type merge -p '{"spec":{"template":{"spec":{"nodeSelector":{"kubernetes.io/hostname":"w-1"}}}}}'
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=150s
# the worker leaves: reset it (also clear leftover containers; there is no crictl on the image) and drop its Node object
"$N" w-1 "kubeadm reset -f >/dev/null 2>&1 || true"
"$N" w-1 'for c in $(ctr -n k8s.io containers ls -q); do ctr -n k8s.io tasks kill -s SIGKILL $c >/dev/null 2>&1 || true; ctr -n k8s.io containers rm $c >/dev/null 2>&1 || true; done; rm -rf /etc/cni/net.d/*; true'
"$N" w-1 "test ! -e /etc/kubernetes/kubelet.conf && ! systemctl is-active --quiet kubelet"
kubectl delete node w-1 --wait=true
# no valid token must be left
"$N" cp-1 "for t in \$(kubeadm token list | awk 'NR>1{print \$1}'); do kubeadm token delete \$t; done; true"
"$N" cp-1 "[ \$(kubeadm token list | grep -c '^[a-z0-9]\\{6\\}\\.') -eq 0 ]"
for i in $(seq 1 40); do
  ph=$(kubectl -n "$KA_P_NS" get pods -o jsonpath='{.items[*].status.phase}')
  [ "$ph" = "Pending" ] && exit 0
  sleep 3
done
echo "the pod did not become Pending alone" >&2; exit 1
