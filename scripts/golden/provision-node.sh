#!/usr/bin/env bash
# Runs INSIDE the builder VM as a sudo-capable user. Turns an Ubuntu 22.04 cloud image into the KubeArena node golden image.
# Idempotent: safe to re-run on top of an earlier golden image.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
K8S_MINOR="${K8S_MINOR:-v1.35}"
YQ_VERSION="${YQ_VERSION:-v4.47.1}"
LOCAL_PATH_VERSION="${LOCAL_PATH_VERSION:-v0.0.31}"
IMAGES=(
  "docker.io/library/busybox:1.36.1"
  "registry.k8s.io/e2e-test-images/agnhost:2.53"
  "docker.io/rancher/local-path-provisioner:${LOCAL_PATH_VERSION}"
)

echo "== kernel modules, sysctl, containerd, kubeadm"
sudo rm -f /etc/apt/sources.list.d/k8s-up.list /etc/apt/keyrings/kubernetes-apt-keyring-up.gpg   # left by an interrupted earlier run
sudo swapoff -a || true
printf 'overlay\nbr_netfilter\n' | sudo tee /etc/modules-load.d/k8s.conf >/dev/null
printf 'net.bridge.bridge-nf-call-iptables = 1\nnet.bridge.bridge-nf-call-ip6tables = 1\nnet.ipv4.ip_forward = 1\n' | sudo tee /etc/sysctl.d/99-k8s.conf >/dev/null
sudo modprobe overlay; sudo modprobe br_netfilter; sudo sysctl --system >/dev/null 2>&1 || true
sudo apt-get update -qq
sudo apt-get install -y -qq apt-transport-https ca-certificates curl gpg containerd >/dev/null
sudo mkdir -p /etc/containerd; containerd config default | sudo tee /etc/containerd/config.toml >/dev/null
sudo sed -i 's/SystemdCgroup = false/SystemdCgroup = true/' /etc/containerd/config.toml
sudo systemctl restart containerd; sudo systemctl enable containerd >/dev/null 2>&1
sudo mkdir -p /etc/apt/keyrings
curl -fsSL "https://pkgs.k8s.io/core:/stable:/${K8S_MINOR}/deb/Release.key" | sudo gpg --dearmor --yes -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
echo "deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/${K8S_MINOR}/deb/ /" | sudo tee /etc/apt/sources.list.d/kubernetes.list >/dev/null
sudo apt-get update -qq
sudo apt-get install -y -qq kubelet kubeadm kubectl >/dev/null
sudo apt-mark hold kubelet kubeadm kubectl >/dev/null
sudo systemctl enable kubelet >/dev/null 2>&1
sudo kubeadm config images pull --kubernetes-version "$(kubeadm version -o short)" >/dev/null 2>&1

echo "== cluster add-on manifests and images (the sandbox has no internet)"
sudo mkdir -p /opt/cni
# CALICO_VERSION pins the Calico release (e.g. v3.33.0); unset, the latest release at build time is used
CV="${CALICO_VERSION:-}"
if [ -z "$CV" ]; then
  curl -fsSL https://api.github.com/repos/projectcalico/calico/releases/latest -o /tmp/rel.json
  CV=$(grep -m1 '"tag_name"' /tmp/rel.json | cut -d'"' -f4); rm -f /tmp/rel.json
fi
sudo curl -fsSL -o /opt/cni/calico.yaml "https://raw.githubusercontent.com/projectcalico/calico/${CV}/manifests/calico.yaml"
sudo curl -fsSL -o /opt/cni/local-path.yaml "https://raw.githubusercontent.com/rancher/local-path-provisioner/${LOCAL_PATH_VERSION}/deploy/local-path-storage.yaml"
# kind ships a default StorageClass called "standard"; scenarios were validated against it
sudo sed -i '/^kind: StorageClass/,/^---/ s/^  name: local-path$/  name: standard\n  annotations:\n    storageclass.kubernetes.io\/is-default-class: "true"/' /opt/cni/local-path.yaml
for img in $(grep -E '^\s+image:' /opt/cni/calico.yaml | awk '{print $2}' | sort -u) "${IMAGES[@]}"; do
  sudo ctr -n k8s.io images pull "$img" >/dev/null 2>&1 || echo "pull failed: $img"
done
echo "calico=$CV; images in containerd: $(sudo ctr -n k8s.io images ls -q | wc -l)"

echo "== tools a candidate expects (practice profile; the strict exam profile is a later release)"
sudo apt-get install -y -qq vim jq wget man-db bash-completion openssh-client netcat-openbsd dnsutils iputils-ping less >/dev/null
sudo curl -fsSL -o /usr/local/bin/yq "https://github.com/mikefarah/yq/releases/download/${YQ_VERSION}/yq_linux_amd64"; sudo chmod 755 /usr/local/bin/yq
sudo tee /etc/profile.d/kubearena.sh >/dev/null <<'PROFILE'
alias k=kubectl
export EDITOR=vim
if command -v kubectl >/dev/null; then source <(kubectl completion bash); complete -o default -F __start_kubectl k; fi
PROFILE

echo "== helm, etcdctl/etcdutl, crictl (CKA/CKAD tasks use them; the sandbox has no internet)"
gh_latest() { local j; j="$(curl -fsSL "https://api.github.com/repos/$1/releases/latest")"; printf '%s\n' "$j" | grep -m1 '"tag_name"' | cut -d'"' -f4; }
gh_latest_like() { local j; j="$(curl -fsSL "https://api.github.com/repos/$1/releases?per_page=100")"; printf '%s\n' "$j" | grep '"tag_name"' | cut -d'"' -f4 | grep -E "$2" | grep -v -E 'rc|alpha|beta' | head -1; }
fetch() { curl -fsSL -o "$2" "$1"; }   # download first: piping into tar can end early and make curl fail with exit 23
T="$(mktemp -d)"
HV="${HELM_VERSION:-$(gh_latest_like helm/helm '^v3\.')}"     # the exams use Helm 3
fetch "https://get.helm.sh/helm-${HV}-linux-amd64.tar.gz" "$T/helm.tgz"; sudo tar -xzf "$T/helm.tgz" -C /usr/local/bin --strip-components=1 linux-amd64/helm
EV="${ETCD_VERSION:-$(gh_latest_like etcd-io/etcd '^v3\.6\.')}"   # same minor as the etcd that kubeadm 1.35 deploys
fetch "https://github.com/etcd-io/etcd/releases/download/${EV}/etcd-${EV}-linux-amd64.tar.gz" "$T/etcd.tgz"
sudo tar -xzf "$T/etcd.tgz" -C /usr/local/bin --strip-components=1 "etcd-${EV}-linux-amd64/etcdctl" "etcd-${EV}-linux-amd64/etcdutl"
CRV="${CRICTL_VERSION:-v1.35.0}"
fetch "https://github.com/kubernetes-sigs/cri-tools/releases/download/${CRV}/crictl-${CRV}-linux-amd64.tar.gz" "$T/crictl.tgz"
sudo tar -xzf "$T/crictl.tgz" -C /usr/local/bin crictl; rm -rf "$T"
printf 'runtime-endpoint: unix:///run/containerd/containerd.sock\nimage-endpoint: unix:///run/containerd/containerd.sock\n' | sudo tee /etc/crictl.yaml >/dev/null
sudo chmod 755 /usr/local/bin/helm /usr/local/bin/etcdctl /usr/local/bin/etcdutl /usr/local/bin/crictl
echo "helm=$(helm version --short) etcdctl=$(etcdctl version | head -1) crictl=$(crictl --version)"

echo "== v5 add-ons, installed per scenario from /opt/addons (the sandbox has no internet)"
# Traefik serves both Ingress and Gateway API from one controller; NodePorts 30080 (web) and 30443 (websecure).
GATEWAY_API_VERSION="${GATEWAY_API_VERSION:-v1.6.2}"; TRAEFIK_CHART="${TRAEFIK_CHART:-41.6.1}"
METRICS_SERVER_VERSION="${METRICS_SERVER_VERSION:-v0.9.0}"; REGISTRY_IMAGE="${REGISTRY_IMAGE:-docker.io/library/registry:2.8.3}"
UPGRADE_MINOR="${UPGRADE_MINOR:-v1.36}"
A=/opt/addons; sudo mkdir -p $A/charts
sudo curl -fsSL -o $A/gateway-api-crds.yaml "https://github.com/kubernetes-sigs/gateway-api/releases/download/${GATEWAY_API_VERSION}/standard-install.yaml"
helm repo add traefik https://traefik.github.io/charts >/dev/null 2>&1 || true; helm repo update >/dev/null
T="$(mktemp -d)"; helm pull traefik/traefik --version "$TRAEFIK_CHART" -d "$T"; sudo cp "$T"/traefik-*.tgz $A/charts/
helm template traefik "$T"/traefik-*.tgz --namespace traefik --include-crds \
  --set providers.kubernetesGateway.enabled=true --set gateway.enabled=false \
  --set service.spec.type=NodePort --set ports.web.nodePort=30080 --set ports.websecure.nodePort=30443 \
  --set deployment.podAnnotations.kubearena/addon=traefik | sudo tee $A/traefik.yaml >/dev/null
printf 'apiVersion: v1\nkind: Namespace\nmetadata: {name: traefik}\n---\n' | sudo tee $A/traefik-namespace.yaml >/dev/null
curl -fsSL "https://github.com/kubernetes-sigs/metrics-server/releases/download/${METRICS_SERVER_VERSION}/components.yaml" \
  | sed 's#^\(\s*\)- --secure-port=10250#&\n\1- --kubelet-insecure-tls#' | sudo tee $A/metrics-server.yaml >/dev/null
grep -q -- '--kubelet-insecure-tls' $A/metrics-server.yaml
for img in $(grep -hE '^\s+image:' $A/traefik.yaml $A/metrics-server.yaml | awk '{print $2}' | tr -d '"' | sort -u) "$REGISTRY_IMAGE" docker.io/library/alpine:3.22; do
  img=$(echo "$img" | sed -E 's#^docker\.io/([^/]+)$#docker.io/library/\1#')   # ctr needs the full name of official images
  sudo ctr -n k8s.io images pull "$img" >/dev/null 2>&1 || echo "pull failed: $img"
done
echo "== registry and image building: podman/buildah on every host, a registry at base:5000 started by the scenarios that need it"
sudo apt-get install -y -qq podman buildah haproxy >/dev/null
# podman drops /etc/cni/net.d/87-podman-bridge.conflist; the provider removes it on cluster nodes before kubeadm init
sudo systemctl disable --now haproxy >/dev/null 2>&1 || true   # started only by the HA topology (load balancer on base)
printf '[[registry]]\nlocation = "base:5000"\ninsecure = true\n' | sudo tee /etc/containers/registries.conf.d/50-kubearena.conf >/dev/null
for img in "$REGISTRY_IMAGE" docker.io/library/busybox:1.36.1 docker.io/library/alpine:3.22; do
  sudo podman pull -q "$img" >/dev/null; podman pull -q "$img" >/dev/null || true   # root and rootless (ubuntu) storage
done
# containerd on the cluster nodes pulls from the in-sandbox registry over plain HTTP
# the CRI image service honours certs.d only when config_path names exactly that directory: containerd 2.2's default
# list '/etc/containerd/certs.d:/etc/docker/certs.d' made pods pull base:5000 over HTTPS and fail (found in v5)
sudo sed -i -E "/io\.containerd\.cri\.v1\.images'\.registry\]/,/^\s*\[/ s#^(\s*config_path = ).*#\1'/etc/containerd/certs.d'#" /etc/containerd/config.toml
grep -Eq "^\s*config_path = '/etc/containerd/certs\.d'\s*$" /etc/containerd/config.toml
sudo mkdir -p /etc/containerd/certs.d/base:5000
printf 'server = "http://base:5000"\n\n[host."http://base:5000"]\n  capabilities = ["pull", "resolve"]\n  skip_verify = true\n' | sudo tee /etc/containerd/certs.d/base:5000/hosts.toml >/dev/null
sudo systemctl restart containerd
echo "== offline package mirror for a kubeadm upgrade to ${UPGRADE_MINOR} (file:/opt/k8s-mirror/${UPGRADE_MINOR})"
sudo apt-get install -y -qq dpkg-dev >/dev/null
M=/opt/k8s-mirror/${UPGRADE_MINOR}; sudo mkdir -p $M
echo "deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring-up.gpg] https://pkgs.k8s.io/core:/stable:/${UPGRADE_MINOR}/deb/ /" | sudo tee /etc/apt/sources.list.d/k8s-up.list >/dev/null
curl -fsSL "https://pkgs.k8s.io/core:/stable:/${UPGRADE_MINOR}/deb/Release.key" | sudo gpg --dearmor --yes -o /etc/apt/keyrings/kubernetes-apt-keyring-up.gpg
sudo apt-get update -qq
UPV=$(apt-cache madison kubeadm | awk -v m="${UPGRADE_MINOR#v}" '$3 ~ "^"m"\\." && !v {v = $3} END {print v}')   # no early exit: SIGPIPE + pipefail
[ -n "$UPV" ]
(cd $M && sudo apt-get download -qq "kubeadm=$UPV" "kubelet=$UPV" "kubectl=$UPV" >/dev/null && sudo sh -c 'dpkg-scanpackages --multiversion . /dev/null > Packages' && sudo gzip -kf Packages)
sudo rm -f /etc/apt/sources.list.d/k8s-up.list /etc/apt/keyrings/kubernetes-apt-keyring-up.gpg; sudo apt-get update -qq
dpkg-deb -x "$M"/kubeadm_*.deb "$T/kubeadm-up"
for img in $("$T"/kubeadm-up/usr/bin/kubeadm config images list --kubernetes-version "v${UPV%%-*}" 2>/dev/null); do
  sudo ctr -n k8s.io images pull "$img" >/dev/null 2>&1 || echo "pull failed: $img"
done
rm -rf "$T"
echo "addons: gateway-api=$GATEWAY_API_VERSION traefik-chart=$TRAEFIK_CHART metrics-server=$METRICS_SERVER_VERSION upgrade=$UPV podman=$(podman --version | awk '{print $3}')"

echo "== networking independent of the NIC's MAC, faster boot"
sudo mkdir -p /etc/cloud/cloud.cfg.d
echo 'network: {config: disabled}' | sudo tee /etc/cloud/cloud.cfg.d/99-disable-network-config.cfg >/dev/null
sudo rm -f /etc/netplan/50-cloud-init.yaml
printf 'network:\n  version: 2\n  ethernets:\n    all-en:\n      match: {name: "e*"}\n      dhcp4: true\n      dhcp-identifier: mac\n' | sudo tee /etc/netplan/01-dhcp.yaml >/dev/null
sudo chmod 600 /etc/netplan/01-dhcp.yaml
sudo systemctl disable --now snapd.service snapd.socket snapd.seeded.service snapd.apparmor.service 2>/dev/null || true
sudo apt-get purge -y -qq snapd lxd-installer >/dev/null 2>&1 || true
sudo systemctl disable apt-daily.timer apt-daily-upgrade.timer motd-news.timer fwupd-refresh.timer ua-timer.timer 2>/dev/null || true
sudo systemctl disable unattended-upgrades.service ModemManager.service multipathd.service multipathd.socket udisks2.service 2>/dev/null || true
sudo systemctl mask systemd-networkd-wait-online.service >/dev/null 2>&1 || true
sudo sed -i -E 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=0/' /etc/default/grub
grep -q GRUB_RECORDFAIL_TIMEOUT /etc/default/grub || echo 'GRUB_RECORDFAIL_TIMEOUT=0' | sudo tee -a /etc/default/grub >/dev/null
sudo update-grub >/dev/null 2>&1 || true

echo "== make every clone look like a first boot"
sudo cloud-init clean --logs --seed
sudo truncate -s0 /etc/machine-id; sudo rm -f /var/lib/dbus/machine-id
sudo rm -f /home/*/.ssh/known_hosts /var/log/*.log 2>/dev/null || true
sudo journalctl --rotate >/dev/null 2>&1 || true
sync
echo "provisioned: kubeadm=$(kubeadm version -o short) containerd=$(containerd --version | awk '{print $3}') used=$(df -h / | awk 'NR==2{print $3}')"
