# Must FAIL: swap is turned off for now only; the fstab entry stays, so it comes back after a reboot. All the rest is done properly.
@w-1 swapoff -a
@w-1 printf 'overlay\nbr_netfilter\n' > /etc/modules-load.d/k8s.conf
@w-1 modprobe overlay && modprobe br_netfilter
@w-1 printf 'net.bridge.bridge-nf-call-iptables = 1\nnet.ipv4.ip_forward = 1\n' > /etc/sysctl.d/99-k8s.conf
@w-1 sysctl --system
@w-1 sed -i 's/^\( *SystemdCgroup = \)false$/\1true/' /etc/containerd/config.toml
@w-1 systemctl restart containerd
