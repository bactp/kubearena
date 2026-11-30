#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/runtimeclasses.yaml"
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
# wait until the sandbox failure is visible as an event
for i in $(seq 1 30); do
  kubectl -n "$KA_P_NS" get events 2>/dev/null | grep -qi 'FailedCreatePodSandBox' && break
  sleep 2
done
