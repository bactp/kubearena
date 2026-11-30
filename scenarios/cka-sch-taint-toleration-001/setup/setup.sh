#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
NODE=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
kubectl label node "$NODE" "dedicated=$KA_P_TEAM"
kubectl taint node "$NODE" "dedicated=$KA_P_TEAM:NoSchedule"
kubectl apply -f "$KA_FIXTURES/web.yaml"
sleep 5
