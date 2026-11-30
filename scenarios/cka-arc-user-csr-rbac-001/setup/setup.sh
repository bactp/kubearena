#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail

# Hidden oracle files (reference replay only): the selftest replays `kubectl` one command per line on the runner and
# cannot write files, so the manifests the reference solution applies are staged here. They never reach the candidate.
ORC="/tmp/kubearena-oracle/$KA_P_NS"; rm -rf "$ORC"; mkdir -p "$ORC"
cp "$KA_FIXTURES"/oracle-*.yaml "$ORC"/ 2>/dev/null || true
kubectl create namespace "$KA_P_NS"
 kubectl delete csr "$KA_P_USER-access" --ignore-not-found
 kubectl -n "$KA_P_NS" run reader-target --image=busybox:1.36.1 --image-pull-policy=IfNotPresent -- sleep 86400
 # public request material for the oracle only (the private key is discarded)
 openssl req -new -newkey rsa:2048 -nodes -keyout /dev/null -subj "/CN=$KA_P_USER" -out "$ORC/req.csr" 2>/dev/null
 REQ=$(base64 -w0 < "$ORC/req.csr")
 SIGNER=kubernetes.io/kube-apiserver-client
 cat > "$ORC/oracle-csr.yaml" <<EOF
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata:
  name: $KA_P_USER-access
spec:
  request: $REQ
  signerName: $SIGNER
  expirationSeconds: 86400
  usages: [client auth]
EOF
 SIGNER=kubernetes.io/legacy-unknown
 cat > "$ORC/oracle-wrong-legacy.yaml" <<EOF
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata:
  name: $KA_P_USER-access
spec:
  request: $REQ
  signerName: $SIGNER
  expirationSeconds: 86400
  usages: [client auth]
EOF
 rm -f "$ORC/req.csr"
