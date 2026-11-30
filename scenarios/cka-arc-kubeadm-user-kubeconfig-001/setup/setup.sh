#!/usr/bin/env bash
# Precondition check only: the starting state is a cluster without the account. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
"$N" cp-1 "test -f /etc/kubernetes/pki/ca.key && command -v yq >/dev/null && command -v openssl >/dev/null"
"$N" cp-1 "rm -f /home/ubuntu/$KA_P_USER.conf"
if kubectl get clusterrolebinding -o json | grep -q "\"$KA_P_GRP\""; then echo "a binding for the group already exists" >&2; exit 1; fi
