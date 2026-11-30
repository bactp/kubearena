#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/volume.yaml"
kubectl apply -f "$KA_FIXTURES/claim.yaml"
kubectl -n "$KA_P_NS" wait --for=jsonpath='{.status.phase}'=Bound "pvc/${KA_P_APP}-claim" --timeout=90s
kubectl -n "$KA_P_NS" delete pvc "${KA_P_APP}-claim" --wait=true
kubectl wait --for=jsonpath='{.status.phase}'=Released "pv/${KA_P_APP}-vol" --timeout=90s
kubectl apply -f "$KA_FIXTURES/claim.yaml"
kubectl apply -f "$KA_FIXTURES/deployment.yaml"
sleep 3
