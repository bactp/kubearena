#!/usr/bin/env bash
# Node-level fault on w-1 injected through the platform's node exec channel. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
N="$KA_NODE_EXEC"
K=/etc/kubernetes/kubelet.conf
"$N" w-1 "grep -qE '^ *server: https://[0-9.]+:6443\$' $K && grep -q 'client-certificate: /var/lib/kubelet/pki/kubelet-client-current.pem' $K"
"$N" w-1 "sed -i -E 's#^( *server: https://[0-9.]+):6443\$#\1:$KA_P_BADPORT#' $K && grep -qE ':$KA_P_BADPORT\$' $K"
"$N" w-1 "systemctl restart kubelet"
# wait until the control plane has noticed: the task starts from a NotReady node
ok=""
for i in $(seq 1 60); do
  st=$(kubectl get node w-1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')
  if [ "$st" != "True" ]; then ok=1; break; fi
  sleep 5
done
[ -n "$ok" ] || { echo "w-1 never went NotReady" >&2; exit 1; }
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/app.yaml"
