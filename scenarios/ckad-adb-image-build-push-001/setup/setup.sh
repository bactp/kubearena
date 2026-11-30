#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_NODES, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
wk() { "$N" -u base "$@"; }          # on the workstation as the ubuntu user

# golden image v5: podman, the registry image and the busybox base image in local storage
"$N" base 'podman --version >/dev/null && podman image exists docker.io/library/registry:2.8.3'
wk 'podman image exists docker.io/library/busybox:1.36.1'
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

# the build directory: the final script (not executable) and a draft Containerfile that does not build offline
wk "rm -rf ~/$KA_P_APP && mkdir -p ~/$KA_P_APP"
cat <<EOF_SCRIPT | wk "cat > ~/$KA_P_APP/serve.sh && chmod 0644 ~/$KA_P_APP/serve.sh"
#!/bin/sh
# Start script of the $KA_P_APP page. Final version: do not edit.
set -e
mkdir -p /tmp/www
printf '%s %s uid=%s\n' "$KA_P_APP" "\${APP_VERSION:-dev}" "\$(id -u)" > /tmp/www/index.html
exec httpd -f -p 8080 -h /tmp/www
EOF_SCRIPT
cat <<'EOF_CF' | wk "cat > ~/$KA_P_APP/Containerfile"
# Draft: the image for the page. Does not build yet.
FROM busybox:latest
COPY server.sh /usr/local/bin/serve.sh
CMD ["serve.sh"]
EOF_CF

kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create service clusterip "$KA_P_APP" --tcp=80:8080
# the Deployment already points at the target image; its pods wait (ImagePullBackOff) until the image is pushed
kubectl -n "$KA_P_NS" create deployment "$KA_P_APP" --image="base:5000/$KA_P_APP:$KA_P_TAG" --replicas=2 --port=8080
