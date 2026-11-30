#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create serviceaccount "$KA_P_SA"
# a manifest, not `create role`: kubectl would infer the right apiGroup (apps) for deployments, the fault is the empty group
kubectl -n "$KA_P_NS" apply -f - <<YAML
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata: {name: $KA_P_APP-deployer}
rules:
- {apiGroups: [""], resources: [deployments], verbs: [get, list, patch]}
- {apiGroups: [""], resources: [deployments/scale], verbs: [update]}
YAML
kubectl -n "$KA_P_NS" create rolebinding "$KA_P_APP-deployer" --role="$KA_P_APP-deployer" --serviceaccount="$KA_P_NS:$KA_P_SA"
