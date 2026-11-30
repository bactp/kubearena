# Prepare a node for installation

## Approach
A machine has to meet the kubeadm prerequisites before it can join a cluster. On `w-1` swap is active (a swap file listed in fstab), IP forwarding and bridge netfilter are off (sysctl values 0, the `br_netfilter` module not loaded), and the runtime has been left on the `cgroupfs` driver while the kubelet will use `systemd`. The preparation is the standard one: modules persisted in `/etc/modules-load.d`, sysctls in `/etc/sysctl.d`, swap off and removed from fstab, `SystemdCgroup = true` in containerd's config plus a restart. The join itself is not part of this scenario (see `cka-arc-kubeadm-join-worker-001`).

## What the verifier checks
Live state and boot persistence of each prerequisite are separate criteria (modules loaded / listed in modules-load.d, sysctls now / in sysctl files, no swap now / no swap in fstab, the running runtime reports SystemdCgroup and the config file says so). Guard: containerd is still active.

## Why shortcuts fail
Live-only fixes fail the persistence criteria; swapping off without editing fstab fails `swap_not_in_fstab`; fixing only what the preflight reports leaves containerd on `cgroupfs`.
