#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
# Hidden oracle files (reference replay only): the selftest replays commands one per line on the runner, so the
# manifests the reference solution applies are staged here. They never reach the candidate.
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"
cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/ 2>/dev/null || true
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
# Candidate workstation (base VM): the Kustomize base to be customised.
"$N" -u base 'rm -rf ~/kustomize-lab && mkdir -p ~/kustomize-lab/base ~/kustomize-lab/overlays'
for f in "$KA_FIXTURES"/tree-base--*; do
  b=$(basename "$f"); file=${b#tree-base--}
  "$N" -u base "cat > ~/kustomize-lab/base/$file" < "$f"
done
"$N" -u base 'ls ~/kustomize-lab/base' >&2
# Hidden oracle trees (reference replay only), staged in the platform pod.
mkdir -p "$ORC/base" "$ORC/base-edited"
for f in "$KA_FIXTURES"/tree-base--*; do b=$(basename "$f"); cp "$f" "$ORC/base/${b#tree-base--}"; done
cp "$ORC/base"/* "$ORC/base-edited/"
for f in "$KA_FIXTURES"/tree-baseedited--*; do b=$(basename "$f"); cp "$f" "$ORC/base-edited/${b#tree-baseedited--}"; done
for f in "$KA_FIXTURES"/tree-ov-*; do
  b=$(basename "$f"); b=${b#tree-ov-}; dir=${b%%--*}
  mkdir -p "$ORC/overlays/$dir"; cp "$f" "$ORC/overlays/$dir/${b#*--}"
done
