#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/quota.yaml"
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
# the ReplicaSet controller needs a moment to record the first rejected pod creation
for i in $(seq 1 20); do
  kubectl -n "$KA_P_NS" get events 2>/dev/null | grep -q FailedCreate && break
  sleep 1
done
