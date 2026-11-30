#!/usr/bin/env bash
# The worker's kubelet watches a non-default static pod directory; the agent manifest was dropped into the default
# directory on w-1 (ignored) and also onto cp-1 (where it runs). Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
D="/etc/kubernetes/$KA_P_DIR"
kubectl create namespace "$KA_P_NS"
"$N" w-1 "grep -q '^staticPodPath: /etc/kubernetes/manifests\$' /var/lib/kubelet/config.yaml"
"$N" cp-1 "grep -q '^staticPodPath: /etc/kubernetes/manifests\$' /var/lib/kubelet/config.yaml"
"$N" w-1 "mkdir -p $D && sed -i 's#^staticPodPath: .*#staticPodPath: $D#' /var/lib/kubelet/config.yaml && grep -q '^staticPodPath: $D\$' /var/lib/kubelet/config.yaml"
"$N" w-1 "cat > $D/$KA_P_OTHER.yaml" <<EOF2
apiVersion: v1
kind: Pod
metadata:
  name: $KA_P_OTHER
  namespace: $KA_P_NS
  labels:
    role: node-service
spec:
  containers:
  - name: main
    image: busybox:1.36.1
    imagePullPolicy: IfNotPresent
    command: ["sh", "-c", "echo $KA_P_OTHER up; while true; do sleep 30; done"]
EOF2
agent() {
cat <<EOF2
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
    command: ["sh", "-c", "echo agent started on \$(hostname); while true; do sleep 30; done"]
EOF2
}
agent | "$N" w-1 "cat > /etc/kubernetes/manifests/$KA_P_NAME.yaml"
"$N" w-1 "systemctl restart kubelet"
agent | "$N" cp-1 "cat > /etc/kubernetes/manifests/$KA_P_NAME.yaml"
for i in $(seq 1 60); do
  if kubectl -n "$KA_P_NS" get pod "$KA_P_OTHER-w-1" "$KA_P_NAME-cp-1" >/dev/null 2>&1; then break; fi
  sleep 3
done
kubectl -n "$KA_P_NS" wait --for=condition=Ready "pod/$KA_P_OTHER-w-1" "pod/$KA_P_NAME-cp-1" --timeout=120s
sleep 10
if kubectl -n "$KA_P_NS" get pod "$KA_P_NAME-w-1" >/dev/null 2>&1; then echo "agent unexpectedly runs on w-1" >&2; exit 1; fi
