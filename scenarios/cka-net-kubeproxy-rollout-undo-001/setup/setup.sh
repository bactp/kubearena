#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl -n kube-system rollout status daemonset/kube-proxy --timeout=120s
kubectl -n kube-system set image daemonset/kube-proxy kube-proxy=registry.k8s.io/kube-proxy:v1.35.99-broken
for i in $(seq 1 40); do
  n=$(kubectl -n kube-system get pods -l k8s-app=kube-proxy --field-selector=status.phase=Running -o name | wc -l)
  [ "$n" -eq 0 ] && break
  sleep 2
done
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/web.yaml"
kubectl apply -f "$KA_FIXTURES/service.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=120s
sleep 5
