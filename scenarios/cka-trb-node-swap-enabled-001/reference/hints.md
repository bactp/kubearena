# Hints
1. Ask the node, not the API: `ssh w-1`, `systemctl status kubelet`, `journalctl -u kubelet -n 30`.
2. The kubelet exits because the host has swap enabled (`swapon --show` or `free -m` shows it). Where does that swap come from, and what would bring it back after a reboot? Look at `/etc/fstab`.
3. `sudo swapoff -a`, remove the swap line from `/etc/fstab`, then `sudo systemctl restart kubelet`.
