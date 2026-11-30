The machine `w-1` was reinstalled from the company's hardened base image and has to become a worker node of this kubeadm cluster again, under the name `w-1`. The Deployment `{{app}}` in namespace `{{ns}}` is pinned to it and its pod is `Pending`. `kubeadm`, `kubelet` and `containerd` are installed, but `kubeadm join` stops in its preflight checks. There is no valid bootstrap token in the cluster either.

Prepare `w-1` (`ssh w-1`, you have sudo; `ssh cp-1` for the control plane) so that, now **and after a reboot**, containerd serves the CRI API (with the systemd cgroup driver it already has) and is started at boot.

The `{{hard}}` hardening baseline of the image (blocked kernel modules, network hardening sysctls, the containerd settings) must stay in force: do not remove it. Then join `w-1` with a fresh bootstrap token that expires; do not bypass the preflight checks and do not give the worker administrator credentials.

When you are done `w-1` is `Ready` and the pod of `{{app}}` runs on it.
