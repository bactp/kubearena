#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# right after the cluster is created CoreDNS may still be crash-looping (loop detection while the node network settles)
kubectl -n kube-system rollout status deployment/coredns --timeout=240s
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/sts.yaml"
kubectl apply -f "$KA_FIXTURES/service.yaml"
kubectl -n "$KA_P_NS" rollout status statefulset/"$KA_P_SVC" --timeout=120s
# a freshly created sandbox may still have CoreDNS crash-looping: wait until the pod names resolve (the baseline needs it)
for i in $(seq 1 60); do
  kubectl -n ka-probe exec probe -- nslookup "$KA_P_SVC-0.$KA_P_SVC.$KA_P_NS.svc.cluster.local" >/dev/null 2>&1 && break
  sleep 2
done
