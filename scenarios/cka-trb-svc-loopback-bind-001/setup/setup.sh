#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/app.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=150s
