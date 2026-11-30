#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/volume.yaml"
kubectl apply -f "$KA_FIXTURES/claim.yaml"
kubectl -n "$KA_P_NS" wait --for=jsonpath='{.status.phase}'=Bound "pvc/${KA_P_APP}-store" --timeout=90s
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=120s
