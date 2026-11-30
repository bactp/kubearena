#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/ingressclass.yaml"
kubectl apply -f "$KA_FIXTURES/app.yaml"
kubectl apply -f "$KA_FIXTURES/ingress.yaml"
