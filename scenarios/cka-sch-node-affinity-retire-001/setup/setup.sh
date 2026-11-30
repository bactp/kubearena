#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"
cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/
kubectl create namespace "$KA_P_NS"
OLD="$KA_P_RETIRING"
NEW=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[*].metadata.name}' | tr ' ' '\n' | grep -vx "$OLD")
[ "$(echo "$NEW" | wc -w)" = 1 ] && kubectl get node "$OLD" >/dev/null
CP=$(kubectl get nodes -l node-role.kubernetes.io/control-plane -o jsonpath='{.items[0].metadata.name}')
kubectl label node "$CP" pool=system --overwrite
kubectl label node "$OLD" "pool=$KA_P_POOL" hwgen=gen1 disktype=ssd --overwrite
kubectl label node "$NEW" "pool=$KA_P_POOL" hwgen=gen2 disktype=hdd --overwrite
