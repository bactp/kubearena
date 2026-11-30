#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
N="$KA_NODE_EXEC"
"$N" -u base 'command -v curl >/dev/null'
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=150s
kubectl -n "$KA_P_NS" rollout status deployment/shopper --timeout=150s
# the Service balances: 20 requests from one client reach more than one replica
for i in $(seq 1 30); do
  out=$(kubectl -n "$KA_P_NS" exec deploy/shopper -- sh -c "for i in \$(seq 1 20); do wget -q -T 2 -O - http://$KA_P_APP/; done" 2>/dev/null || true)
  n=$(printf '%s\n' "$out" | grep -c "^$KA_P_APP-" || true)
  d=$(printf '%s\n' "$out" | grep "^$KA_P_APP-" | sort -u | wc -l)
  [ "$n" = 20 ] && [ "$d" -ge 2 ] && exit 0
  sleep 2
done
echo "the Service does not answer from all replicas (last: $n answers, $d replicas)" >&2; exit 1
