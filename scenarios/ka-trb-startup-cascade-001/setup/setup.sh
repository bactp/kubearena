#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/configmap.yaml"
kubectl apply -f "$KA_FIXTURES/svc.yaml"
kubectl apply -f "$KA_FIXTURES/web.yaml"
sleep 5
