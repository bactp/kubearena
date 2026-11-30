#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_NODES, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
wk() { "$N" -u base "$@"; }          # on the workstation as the ubuntu user
IMG="base:5000/$KA_P_APP:$KA_P_OLDTAG"

# golden image v5: podman, the registry image and the busybox base image in root's storage
"$N" base 'podman --version >/dev/null && podman image exists docker.io/library/registry:2.8.3 && podman image exists docker.io/library/busybox:1.36.1'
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

# the original image, built in a scratch directory that is removed again (no source is left on base)
"$N" base 'bash -s' <<EOS
set -euo pipefail
B=\$(mktemp -d)
cat > \$B/run.sh <<'EOF_RUN'
#!/bin/sh
mkdir -p /tmp/www
printf '%s mode=%s uid=%s\n' "$KA_P_APP" "\${MODE:-unset}" "\$(id -u)" > /tmp/www/index.html
exec httpd -f -p 8080 -h /tmp/www
EOF_RUN
chmod 0755 \$B/run.sh
printf 'FROM docker.io/library/busybox:1.36.1\nCOPY run.sh /app/run.sh\nENV MODE=standard\nWORKDIR /app\nEXPOSE 8080\nCMD ["/app/run.sh"]\n' > \$B/Containerfile
podman build -q -t $IMG \$B >/dev/null
podman push -q $IMG
podman rmi -f $IMG >/dev/null
rm -rf \$B
EOS
"$N" base "curl -sf http://localhost:5000/v2/$KA_P_APP/tags/list | grep -q '\"$KA_P_OLDTAG\"' && test -s /var/lib/kubearena-registry/docker/registry/v2/repositories/$KA_P_APP/_manifests/tags/$KA_P_OLDTAG/current/link"
wk 'rm -rf ~/export && mkdir -p ~/export'

kubectl create namespace "$KA_P_NS"
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata: {name: $KA_P_APP, namespace: $KA_P_NS, labels: {app: $KA_P_APP}}
spec:
  replicas: 2
  selector: {matchLabels: {app: $KA_P_APP}}
  template:
    metadata: {labels: {app: $KA_P_APP}}
    spec:
      containers:
      - name: web
        image: $IMG
        ports: [{containerPort: 8080}]
        readinessProbe: {httpGet: {path: /, port: 8080}, periodSeconds: 3}
---
apiVersion: v1
kind: Service
metadata: {name: $KA_P_APP, namespace: $KA_P_NS}
spec:
  selector: {app: $KA_P_APP}
  ports: [{port: 80, targetPort: 8080}]
EOF
kubectl -n "$KA_P_NS" rollout status "deployment/$KA_P_APP" --timeout=150s
