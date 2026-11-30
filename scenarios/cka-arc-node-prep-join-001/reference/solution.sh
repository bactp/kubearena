# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@w-1 kubeadm join --help | head -n 3
@w-1 swapoff -a
@w-1 sed -i '/\sswap\s/d' /etc/fstab
@w-1 printf 'overlay\nbr_netfilter\n' > /etc/modules-load.d/k8s.conf
@w-1 modprobe overlay && modprobe br_netfilter
@w-1 printf 'net.bridge.bridge-nf-call-iptables = 1\nnet.ipv4.ip_forward = 1\n' > /etc/sysctl.d/99-k8s.conf
@w-1 sysctl --system
@w-1 sed -i 's/^\( *SystemdCgroup = \)false$/\1true/' /etc/containerd/config.toml
@w-1 systemctl restart containerd
@w-1 sysctl -n net.ipv4.ip_forward net.bridge.bridge-nf-call-iptables
