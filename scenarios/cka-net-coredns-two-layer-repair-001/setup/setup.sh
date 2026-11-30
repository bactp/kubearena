#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# right after the cluster is created CoreDNS may still be crash-looping (loop detection while the node network settles)
kubectl -n kube-system rollout status deployment/coredns --timeout=240s
CF="$(mktemp)"
kubectl -n kube-system get configmap coredns -o jsonpath='{.data.Corefile}' | sed 's/kubernetes cluster\.local/kubernetes cluster.lcl/' > "$CF"
grep -q 'cluster.lcl' "$CF"
kubectl -n kube-system create configmap coredns --from-file=Corefile="$CF" --dry-run=client -o yaml | kubectl apply -f -
rm -f "$CF"
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=120s
for i in $(seq 1 20); do
  kubectl -n ka-probe exec probe -- nslookup kubernetes.default.svc.cluster.local >/dev/null 2>&1 || break
  sleep 2
done
kubectl create namespace "$KA_P_NS"
