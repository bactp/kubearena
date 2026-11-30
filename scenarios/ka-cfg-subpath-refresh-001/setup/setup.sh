#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/configmap.yaml"
kubectl apply -f "$KA_FIXTURES/service.yaml"
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=120s
