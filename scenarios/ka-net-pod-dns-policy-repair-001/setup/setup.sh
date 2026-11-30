#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/backend.yaml"
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_SVC" --timeout=120s
kubectl apply -f "$KA_FIXTURES/client.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/client --timeout=120s
# the first failed request must be on record before the agent starts
for i in $(seq 1 30); do
  kubectl -n "$KA_P_NS" logs deployment/client 2>/dev/null | grep -q '^FAIL' && break
  sleep 2
done
