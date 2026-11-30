#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl -n kube-system get configmap coredns -o jsonpath='{.data.Corefile}' | grep -q 'forward \. /etc/resolv\.conf'
# start from CoreDNS pods that run the stored Corefile (a reload after an earlier reset can lag by a minute or more)
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=180s
kubectl create namespace "$KA_P_OLD-v2"
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
kubectl -n "$KA_P_OLD-v2" rollout status deployment/gateway --timeout=120s
kubectl -n "$KA_P_OLD-v2" rollout status deployment/"$KA_P_SVC" --timeout=120s
kubectl -n "$KA_P_NS" rollout status deployment/client --timeout=120s
NEW="$KA_P_SVC.$KA_P_OLD-v2.svc.cluster.local"; OLD="$KA_P_SVC.$KA_P_OLD.svc.cluster.local"
for i in $(seq 1 40); do
  if kubectl -n "$KA_P_NS" exec deploy/client -- wget -q -T 2 -O - "http://$NEW/" 2>/dev/null | grep -q "$KA_P_SVC-ok" \
     && ! kubectl -n ka-probe exec probe -- nslookup "$OLD" >/dev/null 2>&1; then exit 0; fi
  sleep 3
done
echo "the new services do not answer, or the old name already resolves" >&2; exit 1
