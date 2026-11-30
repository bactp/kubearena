# Hints
1. `kubectl describe node w-1` and the kubelet journal (`ssh w-1`, `journalctl -u kubelet`) say the network plugin is not ready: the runtime looks for a CNI configuration in `/etc/cni/net.d` and finds none.
2. Who writes that file? The cluster's network plugin runs as a DaemonSet (`kubectl -n kube-system get ds`); its pod installs the CNI binaries and configuration on every node when it starts.
3. Delete the plugin's pod on `w-1` (`kubectl -n kube-system delete pod -l k8s-app=calico-node --field-selector spec.nodeName=w-1`); the DaemonSet recreates it and it writes the configuration back.
