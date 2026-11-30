#!/usr/bin/env bash
set -euo pipefail
N="$KA_NODE_EXEC"
F=/var/lib/kubelet/kubeadm-flags.env
kubectl create namespace "$KA_P_NS"
"$N" w-1 "grep -q '^KUBELET_KUBEADM_ARGS=\".*' $F && ! grep -q node-labels $F"
"$N" w-1 "sed -i 's#^KUBELET_KUBEADM_ARGS=\"\\(.*\\)\"\$#KUBELET_KUBEADM_ARGS=\"\\1 --node-labels=tier=batch\"#' $F && systemctl restart kubelet"
"$N" w-1 "grep -q 'node-labels=tier=batch' $F"
kubectl label node w-1 tier=batch     # what the registration with that flag produced; the kubelet does not rewrite labels of an existing node
kubectl wait --for=condition=Ready node/w-1 --timeout=90s
kubectl apply -f "$KA_FIXTURES/web.yaml"
sleep 5
