# Hints
1. The API only says the node is NotReady. Look at the machine: `ssh w-1`, then ask systemd about the `kubelet` service (`systemctl status kubelet`, `systemctl is-enabled kubelet`).
2. The unit does not run and refuses to be enabled: its state is 'masked', a link to /dev/null that prevents any start. `systemctl unmask` removes it.
3. `sudo systemctl unmask kubelet`, then `sudo systemctl enable --now kubelet` (running now and at the next boot). Wait for `kubectl get nodes`.
