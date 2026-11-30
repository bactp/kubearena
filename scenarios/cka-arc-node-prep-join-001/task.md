The machine `w-1` is a freshly provisioned VM that is supposed to become a worker node of this kubeadm cluster, named `w-1`. It has `kubeadm`, `kubelet` and `containerd` installed, but it has **not been prepared**: a `kubeadm join` on it would stop in the preflight checks. Do not join it yet; the preparation is the task.

Prepare `w-1` for a Kubernetes node (`ssh w-1`, you have sudo):

- the kernel modules `overlay` and `br_netfilter` are loaded now and loaded again at every boot;
- the sysctl settings `net.ipv4.ip_forward` and `net.bridge.bridge-nf-call-iptables` are 1 now and after a reboot;
- swap is off now and stays off after a reboot;
- the container runtime (containerd) uses the systemd cgroup driver, like the kubelet, in its running process and in its configuration file, and keeps running.
