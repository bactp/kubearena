#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
wk() { "$N" -u base "$@"; }          # run a command on the candidate's workstation `base` as the ubuntu user

# `base` has no kubeconfig on the golden image: give the workstation the cluster-admin one (same as on cp-1)
"$N" cp-1 'cat /etc/kubernetes/admin.conf' | wk 'mkdir -p ~/.kube && cat > ~/.kube/config && chmod 600 ~/.kube/config'
wk 'helm version --short >/dev/null && kubectl version --client >/dev/null'
kubectl create namespace "$KA_P_NS" --dry-run=client -o yaml | kubectl apply -f - >/dev/null

T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/kustomize/base"
cat > "$T/kustomize/base/kustomization.yaml" <<EOF_K
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- deployment.yaml
- service.yaml
EOF_K
cat > "$T/kustomize/base/deployment.yaml" <<EOF_K
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $KA_P_APP
  labels:
    app: $KA_P_APP
spec:
  replicas: 1
  selector:
    matchLabels:
      app: $KA_P_APP
  template:
    metadata:
      labels:
        app: $KA_P_APP
    spec:
      containers:
      - name: web
        image: registry.k8s.io/e2e-test-images/agnhost:2.40
        args: ["netexec", "--http-port=8080"]
        env:
        - name: MODE
          value: standard
        - name: LOG
          value: info
        ports:
        - containerPort: 8080
EOF_K
cat > "$T/kustomize/base/service.yaml" <<EOF_K
apiVersion: v1
kind: Service
metadata:
  name: $KA_P_APP
  labels:
    app: $KA_P_APP
spec:
  selector:
    app: $KA_P_APP
  ports:
  - port: 80
    targetPort: 8080
EOF_K
tar -C "$T" -cz kustomize | wk 'rm -rf ~/kustomize && tar -C ~ -xz'
wk 'kubectl kustomize ~/kustomize/base >/dev/null'
