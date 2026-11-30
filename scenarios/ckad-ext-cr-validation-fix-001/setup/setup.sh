#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# Hidden oracle files (reference replay only): the selftest replays commands one per line on the runner, so the
# manifests the reference solution applies are staged here. They never reach the candidate.
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"
cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/ 2>/dev/null || true
N="$KA_NODE_EXEC"
CRD=reservations.booking.kubearena.example
# CRDs are not covered by the API-level reset: remove an earlier copy so that the trial always starts from the same definition.
kubectl delete crd "$CRD" --ignore-not-found --wait=true >/dev/null
kubectl apply -f "$KA_FIXTURES/crd.yaml"
kubectl wait --for=condition=Established "crd/$CRD" --timeout=60s
kubectl create namespace "$KA_P_NS"
"$N" -u base 'rm -rf ~/reservation-lab && mkdir -p ~/reservation-lab'
"$N" -u base 'cat > ~/reservation-lab/booking.yaml' < "$KA_FIXTURES/booking.yaml"
"$N" -u base 'cat ~/reservation-lab/booking.yaml >/dev/null'
