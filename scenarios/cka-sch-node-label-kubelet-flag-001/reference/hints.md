# Hints
1. `kubectl -n {{ns}} describe pod` says which node selector no node satisfies; `kubectl get node w-1 --show-labels` shows what the node has. Who sets that label?
2. On the node, `systemctl cat kubelet` shows the environment file the kubelet reads its flags from (`/var/lib/kubelet/kubeadm-flags.env`). Look for `--node-labels`.
3. Two places hold the label: the flag, which is applied only when the node registers, and the Node object, which the kubelet does not rewrite afterwards. Correct the flag to `tier=web` on the node, and relabel the object (`kubectl label node w-1 tier=web --overwrite`).
