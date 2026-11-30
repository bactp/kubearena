#!/usr/bin/env bash
# Precondition check only: the starting state is a default kubeadm certificate. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
"$N" cp-1 "openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -ext subjectAltName | grep -q 'DNS:kubernetes.default.svc'"
"$N" cp-1 "! openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -ext subjectAltName | grep -q -e '$KA_P_ALTNAME' -e '$KA_P_ALTIP'"
"$N" cp-1 "test -f /etc/kubernetes/pki/ca.key"
"$N" cp-1 "kubectl --kubeconfig /etc/kubernetes/admin.conf get --raw /readyz" | grep -q '^ok$'
