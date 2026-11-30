#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# idempotent: a previous trial on the same cluster may have left (or changed) the CRD
kubectl delete crd "tickets.${KA_P_GRP}.kubearena.example" --ignore-not-found --wait=true
kubectl apply -f "$KA_FIXTURES/crd.yaml"
kubectl wait --for=condition=Established "crd/tickets.${KA_P_GRP}.kubearena.example" --timeout=60s
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/tickets.yaml"
