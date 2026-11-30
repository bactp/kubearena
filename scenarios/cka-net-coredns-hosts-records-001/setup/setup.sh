#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# start from CoreDNS pods that run the stored Corefile (a reload after an earlier reset can lag by a minute or more)
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=180s
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/client.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/scanner --timeout=120s
for i in $(seq 1 40); do
  if kubectl -n ka-probe exec probe -- nslookup kubernetes.default.svc.cluster.local >/dev/null 2>&1 \
     && ! kubectl -n ka-probe exec probe -- nslookup "$KA_P_H1.$KA_P_ZONE" >/dev/null 2>&1; then exit 0; fi
  sleep 3
done
echo "cluster DNS is not in its baseline state" >&2; exit 1
