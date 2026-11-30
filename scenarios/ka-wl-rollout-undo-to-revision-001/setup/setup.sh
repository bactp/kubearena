#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=120s
kubectl apply -f "$KA_FIXTURES/service.yaml"
kubectl -n "$KA_P_NS" set env "deployment/$KA_P_APP" MSG="${KA_P_COLOR}-2"
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=120s
kubectl -n "$KA_P_NS" set image "deployment/$KA_P_APP" web=busybox:1.36.99
