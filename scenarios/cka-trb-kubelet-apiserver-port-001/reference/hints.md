# Hints
1. A running kubelet that does not report is usually unable to talk to the API server. On `w-1`, read its journal: `sudo journalctl -u kubelet --no-pager | tail -n 30`.
2. The address the kubelet dials comes from its kubeconfig. `systemctl cat kubelet` shows the `--kubeconfig` flag (`/etc/kubernetes/kubelet.conf`). Compare its `server:` line with the address and port the API server really listens on (from `base`: `kubectl config view --minify | grep server`).
3. Correct the port in `/etc/kubernetes/kubelet.conf` and restart the kubelet (`sudo systemctl restart kubelet`): the file is read only at start.
