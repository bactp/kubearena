# Hints
1. The API says only that the node is NotReady with a runtime problem. On the machine: `systemctl status containerd` and `journalctl -u containerd`.
2. The log says containerd cannot load `/etc/containerd/config.toml` and names a line. Compare that line with the lines around it.
3. Correct the value on that line (it must be the boolean `true`), then `sudo systemctl restart containerd` and wait for the node.
