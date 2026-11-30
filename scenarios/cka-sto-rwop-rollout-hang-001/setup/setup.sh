#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# Hidden oracle file for the reference replay of a negative solution (one command per line, no stdin).
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"; cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/app.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=180s
[ "$(kubectl -n "$KA_P_NS" get pvc "$KA_P_APP-data" -o jsonpath='{.status.phase}')" = Bound ]
# the journal written by release 1 lives only on this volume
kubectl -n "$KA_P_NS" exec deploy/"$KA_P_APP" -- sh -c "echo '$KA_P_APP journal $KA_P_TOKEN' > /data/index.html"
# the update to the new release: its surge pod needs the same ReadWriteOncePod claim and can never be scheduled
kubectl -n "$KA_P_NS" set env deployment/"$KA_P_APP" RELEASE="$KA_P_V2"
for i in $(seq 1 30); do
  ph=$(kubectl -n "$KA_P_NS" get pods -l app="$KA_P_APP" -o jsonpath='{.items[*].status.phase}')
  case " $ph " in *" Pending "*) break ;; esac
  sleep 2
done
sleep 15
ph=$(kubectl -n "$KA_P_NS" get pods -l app="$KA_P_APP" -o jsonpath='{.items[*].status.phase}')
case " $ph " in *" Pending "*) ;; *) echo "no Pending pod: $ph" >&2; exit 1 ;; esac
if kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=5s; then exit 1; fi
