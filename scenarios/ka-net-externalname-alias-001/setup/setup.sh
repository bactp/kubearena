#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl create namespace "$KA_P_NS-data"
kubectl apply -f "$KA_FIXTURES/backend.yaml"
kubectl apply -f "$KA_FIXTURES/client.yaml"
kubectl -n "$KA_P_NS-data" rollout status deployment/"$KA_P_SVC" --timeout=120s
kubectl -n "$KA_P_NS" rollout status deployment/client --timeout=120s
