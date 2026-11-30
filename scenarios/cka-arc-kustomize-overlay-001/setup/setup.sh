#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail

N="$KA_NODE_EXEC"
# Hidden oracle files (reference replay only): the selftest replays `kubectl` one command per line on the runner and
# cannot write files, so the manifests the reference solution applies are staged here. They never reach the candidate.
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"
cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/ 2>/dev/null || true
kubectl create namespace "$KA_P_NS"
# Candidate workstation (base VM): the Kustomize base to be built on.
"$N" -u base 'rm -rf ~/kustomize && mkdir -p ~/kustomize/base ~/kustomize/overlays'
for f in "$KA_FIXTURES"/tree-base--*; do
  b=$(basename "$f"); file=${b#tree-base--}
  "$N" -u base "cat > ~/kustomize/base/$file" < "$f"
done
"$N" -u base 'ls ~/kustomize/base' >&2
for f in "$KA_FIXTURES"/tree-*; do
  b=$(basename "$f"); b=${b#tree-}; dir=${b%%--*}; file=${b#*--}
  if [ "$dir" = base ]; then dst="$ORC/base"; else dst="$ORC/overlays/$dir"; fi
  mkdir -p "$dst"; cp "$f" "$dst/$file"
done
