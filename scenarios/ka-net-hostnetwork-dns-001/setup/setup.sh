#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/backend.yaml"
kubectl apply -f "$KA_FIXTURES/client.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_SVC" --timeout=120s
kubectl -n "$KA_P_NS" rollout status deployment/client --timeout=120s
# wait until the failure is visible in the client's log (three FAIL lines), not a fixed time
for _ in $(seq 1 45); do
  n="$(kubectl -n "$KA_P_NS" logs -l app=client --tail=3 2>/dev/null | grep -c '^FAIL ' || true)"
  [ "${n:-0}" -ge 3 ] && break
  sleep 2
done
