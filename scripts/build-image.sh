#!/usr/bin/env bash
# Build the platform image with docker on this machine and import it into containerd on every worker (no registry yet).
#   KEY=~/.ssh/<worker-key> WORKERS="<worker-1-ip> <worker-2-ip>" scripts/build-image.sh
# SSH_OPTS overrides the host key policy, for example SSH_OPTS='-o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/tmp/kh' after the worker VMs were rebuilt.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${VERSION:-$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml | head -1)}"
IMAGE="${IMAGE:-localhost/kubearena/platform:${VERSION}}"
KEY="${KEY:?set KEY to the ssh private key accepted by the workers}"; WORKERS="${WORKERS:?set WORKERS to the worker node IPs}"
docker build -t "$IMAGE" .
for h in $WORKERS; do
  echo "== importing $IMAGE into $h"
  docker save "$IMAGE" | ssh -i "$KEY" -o BatchMode=yes ${SSH_OPTS:--o StrictHostKeyChecking=accept-new} "ubuntu@$h" 'sudo ctr -n k8s.io images import -' | tail -1
done
echo "$IMAGE"
