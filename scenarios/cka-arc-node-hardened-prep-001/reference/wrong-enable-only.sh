# Must FAIL: containerd is enabled and restarted but the CRI plugin stays in disabled_plugins, so containerd does not serve CRI and no join is possible.
@w-1 systemctl enable containerd && systemctl restart containerd
