#!/usr/bin/env bash
# Prepares one Ubuntu 22.04 VM as a node of the KubeArena management cluster: kernel modules, sysctl, containerd 2.x, kubeadm/kubelet/kubectl pinned,
# and the packages Longhorn needs. Run as root on every node:  ssh ubuntu@<ip> sudo bash -s < node-bootstrap.sh
# Idempotent. Does not run kubeadm init/join.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
K8S_MINOR="${K8S_MINOR:-v1.35}"
K8S_VER="${K8S_VER:-1.35.9}"
# containerd 2.3+/2.4 deletes the golden containerDisk image right after `ctr images import` (it is not a runnable container image); 2.2.1 keeps it
CONTAINERD_VER="${CONTAINERD_VER:-2.2.1-1~ubuntu.22.04~jammy}"

swapoff -a || true
sed -i '/\sswap\s/d' /etc/fstab
printf 'overlay\nbr_netfilter\niscsi_tcp\n' > /etc/modules-load.d/k8s.conf
modprobe overlay; modprobe br_netfilter; modprobe iscsi_tcp
printf 'net.bridge.bridge-nf-call-iptables = 1\nnet.bridge.bridge-nf-call-ip6tables = 1\nnet.ipv4.ip_forward = 1\n' > /etc/sysctl.d/99-k8s.conf
sysctl --system >/dev/null

apt-get update -qq
apt-get install -y -qq apt-transport-https ca-certificates curl gpg jq open-iscsi nfs-common util-linux >/dev/null
systemctl enable --now iscsid >/dev/null 2>&1 || true
systemctl disable --now multipathd multipathd.socket >/dev/null 2>&1 || true   # multipath grabs Longhorn block devices

install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor --yes -o /etc/apt/keyrings/docker.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" > /etc/apt/sources.list.d/docker.list
curl -fsSL "https://pkgs.k8s.io/core:/stable:/${K8S_MINOR}/deb/Release.key" | gpg --dearmor --yes -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
echo "deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/${K8S_MINOR}/deb/ /" > /etc/apt/sources.list.d/kubernetes.list
apt-get update -qq
apt-get install -y -qq --allow-downgrades "containerd.io=${CONTAINERD_VER}" "kubelet=${K8S_VER}-*" "kubeadm=${K8S_VER}-*" "kubectl=${K8S_VER}-*" >/dev/null
apt-mark hold kubelet kubeadm kubectl containerd.io >/dev/null

containerd config default > /etc/containerd/config.toml
sed -i 's/SystemdCgroup = false/SystemdCgroup = true/' /etc/containerd/config.toml
sed -i "s#config_path = ''#config_path = '/etc/containerd/certs.d:/etc/docker/certs.d'#" /etc/containerd/config.toml
systemctl restart containerd; systemctl enable containerd >/dev/null 2>&1
systemctl enable kubelet >/dev/null 2>&1

echo "node ready: $(hostname) containerd $(containerd --version | awk '{print $3}') kubeadm $(kubeadm version -o short) kvm $(test -c /dev/kvm && echo yes || echo NO)"
