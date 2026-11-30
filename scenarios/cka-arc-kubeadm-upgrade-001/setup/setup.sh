#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
# golden image v5: the offline 1.36 mirror, the held 1.35.9 packages
"$N" cp-1 'test -s /opt/k8s-mirror/v1.36/Packages && ls /opt/k8s-mirror/v1.36/kubeadm_1.36.5-1.1_*.deb /opt/k8s-mirror/v1.36/kubelet_1.36.5-1.1_*.deb /opt/k8s-mirror/v1.36/kubectl_1.36.5-1.1_*.deb >/dev/null'
"$N" cp-1 '[ "$(kubeadm version -o short)" = v1.35.9 ] && [ "$(apt-mark showhold | grep -cE "^kube(adm|let|ctl)$")" = 3 ]'
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create configmap "$KA_P_CM" --from-literal=token="$KA_P_TOKEN"
kubectl -n "$KA_P_NS" create deployment "$KA_P_APP" --image=busybox:1.36.1 --replicas=2 -- sleep 86400
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=150s
kubectl -n kube-system rollout status deployment/coredns --timeout=150s
