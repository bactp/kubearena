# Must FAIL: modules, sysctls and swap are fixed persistently (everything the preflight reports) but containerd stays on the cgroupfs driver.
@w-1 swapoff -a
@w-1 sed -i '/\sswap\s/d' /etc/fstab
@w-1 printf 'overlay\nbr_netfilter\n' > /etc/modules-load.d/k8s.conf
@w-1 modprobe overlay && modprobe br_netfilter
@w-1 printf 'net.bridge.bridge-nf-call-iptables = 1\nnet.ipv4.ip_forward = 1\n' > /etc/sysctl.d/99-k8s.conf
@w-1 sysctl --system
