#!/usr/bin/env bash
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl create namespace "$KA_P_NS"
"$N" w-1 "grep -q '^staticPodPath: /etc/kubernetes/manifests\$' /var/lib/kubelet/config.yaml"
"$N" w-1 "cat > /etc/kubernetes/manifests/$KA_P_NAME.yaml" <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: $KA_P_NAME
  namespace: $KA_P_NS
  labels:
    role: node-agent
spec:
  containers:
  - name: agent
  image: busybox:1.36.1
    imagePullPolicy: IfNotPresent
    command: ["sh", "-c", "echo agent-started; while true; do sleep 30; done"]
EOF
sleep 30
if kubectl -n "$KA_P_NS" get pod "$KA_P_NAME-w-1" >/dev/null 2>&1; then echo "the pod exists although the manifest is broken" >&2; exit 1; fi
