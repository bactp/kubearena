#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
for d in "$KA_P_APP" monitor reporter; do kubectl -n "$KA_P_NS" rollout status deployment/"$d" --timeout=150s; done
URL="http://$KA_P_APP.$KA_P_NS.svc.cluster.local/"
# pods on w-1 and node port on w-1 work; from cp-1 nothing answers
for i in $(seq 1 30); do
  kubectl -n "$KA_P_NS" exec deploy/reporter -- wget -q -T 2 -O - "$URL" 2>/dev/null | grep -q "$KA_P_APP-ok" \
    && "$N" -u base "curl -s -m 3 http://w-1:$KA_P_NP/" | grep -q "$KA_P_APP-ok" && break
  [ "$i" = 30 ] && { echo "the application does not answer on w-1" >&2; exit 1; }
  sleep 2
done
