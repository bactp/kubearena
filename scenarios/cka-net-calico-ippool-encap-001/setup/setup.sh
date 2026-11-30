#!/usr/bin/env bash
# Injects the fault. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
N="$KA_NODE_EXEC"
P=ippools.crd.projectcalico.org/default-ipv4-ippool
test "$(kubectl get "$P" -o jsonpath='{.spec.vxlanMode}')" = Always
test "$(kubectl get "$P" -o jsonpath='{.spec.ipipMode}')" = Never
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
for d in "$KA_P_APP" checkout worker; do kubectl -n "$KA_P_NS" rollout status deployment/"$d" --timeout=150s; done
URL="http://10.96.$KA_P_OCT.80/"
reach() { kubectl -n "$KA_P_NS" exec deploy/"$1" -- wget -q -T 2 -O - "$URL" 2>/dev/null | grep -q "$KA_P_APP-ok"; }
dbg() { kubectl -n "$KA_P_NS" get pods -o wide >&2; kubectl get "$P" -o yaml >&2; "$N" cp-1 'ip route | grep -v "^blackhole"' >&2 || true; exit 1; }
for i in $(seq 1 30); do reach checkout && reach worker && break; [ "$i" = 30 ] && { echo "cross-node traffic does not work before the fault" >&2; dbg; }; sleep 2; done
# the change made "to simplify the network": no encapsulation at all
kubectl patch "$P" --type merge -p '{"spec":{"vxlanMode":"Never"}}'
for i in $(seq 1 45); do reach checkout || exit 0; sleep 2; done
echo "cross-node traffic still works without encapsulation" >&2; dbg
