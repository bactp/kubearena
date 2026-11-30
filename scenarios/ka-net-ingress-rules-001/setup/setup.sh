#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
 kubectl create namespace "$KA_P_NS"
 kubectl apply -f "$KA_FIXTURES/backends.yaml"
 kubectl apply -f "$KA_FIXTURES/ingressclass.yaml"
 kubectl -n "$KA_P_NS" rollout status deployment/$KA_P_APP-api --timeout=120s
kubectl -n "$KA_P_NS" rollout status deployment/$KA_P_APP-web --timeout=120s
