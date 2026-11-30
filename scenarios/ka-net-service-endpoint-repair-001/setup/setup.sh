#!/usr/bin/env bash
# Injects the fault. Runs as verifier-admin on the runner. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=120s
kubectl apply -f "$KA_FIXTURES/service-broken.yaml"
