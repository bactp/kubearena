#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create serviceaccount "$KA_P_SA"
kubectl apply -f "$KA_FIXTURES/web.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=120s
