#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# nodes are outside the API reset: remove a label an earlier (wrong) attempt may have left on a node
kubectl label nodes --all disktype- >/dev/null 2>&1 || true
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
for app in "$KA_P_A" "$KA_P_B" "$KA_P_C"; do
  kubectl -n "$KA_P_NS" rollout status deployment/"$app" --timeout=120s
done
sleep 20
