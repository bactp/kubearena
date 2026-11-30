#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/cache.yaml"
kubectl apply -f "$KA_FIXTURES/app.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_CACHE" --timeout=120s
for i in $(seq 1 40); do
  kubectl -n "$KA_P_NS" get pods -l app="$KA_P_APP" -o jsonpath='{.items[*].status.containerStatuses[*].restartCount}' | grep -q '[1-9]' && break
  sleep 3
done
