# Must FAIL: everything is fixed in the running system only (nothing persistent, the runtime stays on cgroupfs).
@w-1 swapoff -a
@w-1 modprobe overlay && modprobe br_netfilter
@w-1 sysctl -w net.ipv4.ip_forward=1 net.bridge.bridge-nf-call-iptables=1
