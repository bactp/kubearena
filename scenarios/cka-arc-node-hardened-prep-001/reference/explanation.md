# Prepare a node built from a hardened image, then join it

## Approach
The hardened image of `w-1` ships containerd with `disabled_plugins = ["io.containerd.grpc.v1.cri"]` (as some vendor packages do) and the unit disabled. Kubeadm's preflight reports the CRI as not running. Fix: remove the CRI plugin from the list, `systemctl enable containerd`, restart it. The rest of the `{{hard}}` baseline (`/etc/modprobe.d/{{hard}}.conf` blocking dccp, rds, tipc and cramfs; `/etc/sysctl.d/zz-{{hard}}.conf`; `SystemdCgroup = true`) does not conflict with Kubernetes and must stay. Then a token with a TTL on `cp-1` and `kubeadm join` on `w-1`.

## What the verifier checks
Live: CRI answers (`crictl info`), containerd active, the kubelet active, `w-1` Ready with its own node certificate, the pinned pod Running on it. Boot: containerd enabled and the config file does not disable the CRI plugin. Guards: the module blocks and the hardening sysctls are still in force at boot, SystemdCgroup is still true, no non-expiring token, the CA and `admin.conf` on `cp-1` are unchanged and the worker has no `admin.conf`.

## Why shortcuts fail
Fixing only the running system (containerd started but not enabled) fails the boot criterion. Enabling containerd without removing the plugin from `disabled_plugins` leaves the CRI off. Deleting the baseline files fails the baseline guards.
