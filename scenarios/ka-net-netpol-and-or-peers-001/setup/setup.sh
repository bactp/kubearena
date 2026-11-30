#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl create namespace "$KA_P_NS-prod"
kubectl create namespace "$KA_P_NS-staging"
kubectl label namespace "$KA_P_NS-prod" env=prod
kubectl label namespace "$KA_P_NS-staging" env=staging
kubectl apply -f "$KA_FIXTURES/workloads.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=120s
kubectl -n "$KA_P_NS" rollout status deployment/api --timeout=120s
kubectl -n "$KA_P_NS-prod" rollout status deployment/api --timeout=120s
kubectl -n "$KA_P_NS-prod" rollout status deployment/batch --timeout=120s
kubectl -n "$KA_P_NS-staging" rollout status deployment/api --timeout=120s
kubectl apply -f "$KA_FIXTURES/policy.yaml"
# wait until the policy is enforced: the staging client must be blocked
for i in $(seq 1 30); do
  kubectl -n "$KA_P_NS-staging" exec deploy/api -- wget -q -T 2 -O - "http://$KA_P_APP.$KA_P_NS.svc.cluster.local/" >/dev/null 2>&1 || exit 0
  sleep 2
done
echo "the policy is not enforced" >&2; exit 1
