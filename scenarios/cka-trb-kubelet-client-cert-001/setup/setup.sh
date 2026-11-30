#!/usr/bin/env bash
# Node-level fault on w-1 injected through the platform's node exec channel. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
N="$KA_NODE_EXEC"
P=/var/lib/kubelet/pki
# the golden image's kubeadm join leaves a rotating client certificate: a dated file and the -current symlink to it
"$N" w-1 "readlink $P/kubelet-client-current.pem | grep -qE 'kubelet-client-20[0-9-]+\.pem\$' && test -s \$(readlink -f $P/kubelet-client-current.pem)"
"$N" w-1 "test ! -e $P/kubelet-client-$KA_P_STAMP.pem && ln -sfn $P/kubelet-client-$KA_P_STAMP.pem $P/kubelet-client-current.pem && systemctl restart kubelet || true"
ok=""
for i in $(seq 1 60); do
  st=$(kubectl get node w-1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')
  if [ "$st" != "True" ]; then ok=1; break; fi
  sleep 5
done
[ -n "$ok" ] || { echo "w-1 never went NotReady" >&2; exit 1; }
"$N" w-1 "test -L $P/kubelet-client-current.pem && ! test -e $P/kubelet-client-current.pem"
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/app.yaml"
