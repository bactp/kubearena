#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl create namespace "$KA_P_NS-partner"
kubectl create namespace "$KA_P_NS-other"
kubectl label namespace "$KA_P_NS-partner" team=partners
kubectl apply -f "$KA_FIXTURES/web.yaml"
kubectl apply -f "$KA_FIXTURES/service.yaml"
kubectl apply -f "$KA_FIXTURES/clients.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=120s
kubectl -n "$KA_P_NS" rollout status deployment/client --timeout=120s
kubectl -n "$KA_P_NS-partner" rollout status deployment/client --timeout=120s
kubectl -n "$KA_P_NS-other" rollout status deployment/client --timeout=120s
kubectl apply -f "$KA_FIXTURES/policies.yaml"
sleep 8
