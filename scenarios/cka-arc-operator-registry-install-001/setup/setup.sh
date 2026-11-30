#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_NODES, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
wk() { "$N" -u base "$@"; }          # on the workstation as the ubuntu user
IMG="notice-operator:$KA_P_TAG"

# golden image v5: podman, the registry image and alpine in root's storage; kubectl on base
"$N" base 'podman --version >/dev/null && podman image exists docker.io/library/registry:2.8.3 && podman image exists docker.io/library/alpine:3.22 && test -x /usr/bin/kubectl'
# every host resolves `base` (the cluster nodes pull from base:5000)
BIP=$("$N" base 'bash -s' <<'EOS'
ip -4 -o addr show scope global | awk '$2 ~ /^e/ {split($4, a, "/"); print a[1]; exit}'
EOS
)
[ -n "$BIP" ]
for h in $KA_NODES; do
  "$N" "$h" "grep -qE '^[0-9.]+\s+base(\s|\$)' /etc/hosts || echo '$BIP base' >> /etc/hosts"
done
# containerd 2.2.1's CRI ignores certs.d while config_path is the default path list
# '/etc/containerd/certs.d:/etc/docker/certs.d' (it then pulls base:5000 over HTTPS): use the single directory
for h in $KA_NODES; do
  [ "$h" = base ] && continue
  "$N" "$h" 'bash -s' <<'EOS'
set -e
C=/etc/containerd/config.toml
if grep -q "config_path = '/etc/containerd/certs.d:/etc/docker/certs.d'" $C; then
  sed -i "s#config_path = '/etc/containerd/certs.d:/etc/docker/certs.d'#config_path = '/etc/containerd/certs.d'#" $C
  systemctl restart containerd
  for i in $(seq 1 30); do crictl info >/dev/null 2>&1 && break; sleep 1; done
fi
EOS
done
for i in $(seq 1 60); do kubectl get --raw /readyz >/dev/null 2>&1 && break; sleep 2; done
# the registry on base, storage on the host
"$N" base 'mkdir -p /var/lib/kubearena-registry && (podman container exists registry || podman run -d --restart=always --name registry -p 5000:5000 -v /var/lib/kubearena-registry:/var/lib/registry docker.io/library/registry:2.8.3 >/dev/null)'
"$N" base 'for i in $(seq 1 30); do curl -sf http://base:5000/v2/ >/dev/null && exit 0; sleep 1; done; exit 1'

# the operator image: a small shell controller around kubectl, built in a scratch directory and pushed
"$N" base 'bash -s' <<EOS
set -euo pipefail
B=\$(mktemp -d)
cp /usr/bin/kubectl \$B/kubectl
cat > \$B/notice-operator <<'EOF_CTL'
#!/bin/sh
# notice-operator: renders every Notice (ops.cnlab.io) into a ConfigMap <name>-notice and marks it Ready.
echo "notice-operator starting as \$(id -u), pod \${HOSTNAME}"
TAB=\$(printf '\t')
while true; do
  if ! kubectl get notices.ops.cnlab.io -A -o jsonpath='{range .items[*]}{.metadata.namespace}{"\t"}{.metadata.name}{"\t"}{.spec.message}{"\n"}{end}' > /tmp/notices 2>/tmp/err; then
    echo "cannot list notices: \$(cat /tmp/err)"
    sleep 5; continue
  fi
  while IFS="\$TAB" read -r ns name msg; do
    [ -n "\$name" ] || continue
    if kubectl -n "\$ns" create configmap "\$name-notice" --from-literal=message="\$msg" --dry-run=client -o yaml \
        | kubectl apply -f - >/dev/null 2>/tmp/err \
       && kubectl -n "\$ns" patch notices.ops.cnlab.io "\$name" --subresource=status --type merge \
        -p "{\"status\":{\"phase\":\"Ready\",\"configMap\":\"\$name-notice\",\"observedBy\":\"\${HOSTNAME}\"}}" >/dev/null 2>>/tmp/err; then
      echo "reconciled \$ns/\$name"
    else
      echo "failed to reconcile \$ns/\$name: \$(tr '\n' ' ' < /tmp/err)"
    fi
  done < /tmp/notices
  sleep 5
done
EOF_CTL
printf 'FROM docker.io/library/alpine:3.22\nCOPY kubectl /usr/local/bin/kubectl\nCOPY notice-operator /usr/local/bin/notice-operator\nENV HOME=/tmp\nUSER 65532\nENTRYPOINT ["/bin/sh", "/usr/local/bin/notice-operator"]\n' > \$B/Containerfile
podman build -q -t base:5000/$IMG \$B >/dev/null
podman push -q base:5000/$IMG
podman rmi -f base:5000/$IMG >/dev/null
rm -rf \$B
EOS
"$N" base "curl -sf http://localhost:5000/v2/notice-operator/tags/list | grep -q '\"$KA_P_TAG\"'"

# the manifests in ~/operator (correct; the half-done installation lacks only the CRD and the sample)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cat > "$T/namespace.yaml" <<'EOF'
apiVersion: v1
kind: Namespace
metadata:
  name: notice-system
EOF
cat > "$T/crd.yaml" <<'EOF'
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: notices.ops.cnlab.io
spec:
  group: ops.cnlab.io
  scope: Namespaced
  names:
    plural: notices
    singular: notice
    kind: Notice
    shortNames: [ntc]
  versions:
  - name: v1alpha1
    served: true
    storage: true
    subresources:
      status: {}
    additionalPrinterColumns:
    - {name: Phase, type: string, jsonPath: .status.phase}
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            required: [message]
            properties:
              message: {type: string}
          status:
            type: object
            properties:
              phase: {type: string}
              configMap: {type: string}
              observedBy: {type: string}
EOF
cat > "$T/rbac.yaml" <<'EOF'
apiVersion: v1
kind: ServiceAccount
metadata:
  name: notice-operator
  namespace: notice-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: notice-operator
rules:
- apiGroups: ["ops.cnlab.io"]
  resources: ["notices"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["ops.cnlab.io"]
  resources: ["notices/status"]
  verbs: ["get", "patch", "update"]
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch", "create", "patch", "update"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: notice-operator
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: notice-operator
subjects:
- kind: ServiceAccount
  name: notice-operator
  namespace: notice-system
EOF
cat > "$T/deployment.yaml" <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: notice-operator
  namespace: notice-system
  labels: {app: notice-operator}
spec:
  replicas: 1
  selector:
    matchLabels: {app: notice-operator}
  template:
    metadata:
      labels: {app: notice-operator}
    spec:
      serviceAccountName: notice-operator
      containers:
      - name: manager
        image: base:5000/$IMG
        imagePullPolicy: IfNotPresent
        securityContext:
          runAsNonRoot: true
          allowPrivilegeEscalation: false
EOF
cat > "$T/sample-notice.yaml" <<EOF
apiVersion: ops.cnlab.io/v1alpha1
kind: Notice
metadata:
  name: $KA_P_NAME
  namespace: $KA_P_NS
spec:
  message: $KA_P_MESSAGE
EOF
tar -C "$T" -cf - . | wk 'rm -rf ~/operator && mkdir -p ~/operator && tar -C ~/operator -xf -'

# the half-done installation: everything but the CRD and the sample; the operator runs and logs that it cannot list notices
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$T/namespace.yaml" -f "$T/rbac.yaml" -f "$T/deployment.yaml"
kubectl -n notice-system rollout status deployment/notice-operator --timeout=200s
for i in $(seq 1 30); do
  kubectl -n notice-system logs deploy/notice-operator 2>/dev/null | grep -q 'cannot list notices' && exit 0
  sleep 3
done
echo "the operator did not report the missing CRD" >&2; exit 1
