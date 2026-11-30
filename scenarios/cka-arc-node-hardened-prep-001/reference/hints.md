# Hints
1. Run `sudo kubeadm join phase preflight` (or start a plain `kubeadm join`) on `w-1` and read every `[ERROR ...]` line: the container runtime is reported as not running. The error says the CRI service is unknown: look at the top of `/etc/containerd/config.toml` (`disabled_plugins`).
2. Edit only the `disabled_plugins` list, then restart containerd and check with `sudo crictl info`. Keep the rest of the file, in particular `SystemdCgroup = true`.
3. "At boot" means `systemctl is-enabled containerd` says enabled. Then create a token with a TTL on `cp-1` (`kubeadm token create --ttl 1h --print-join-command`) and run the join on `w-1`. Do not delete the files of the hardening baseline.
