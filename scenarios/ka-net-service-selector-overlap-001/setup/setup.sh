#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_A" --timeout=120s
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_B" --timeout=120s
sleep 3
