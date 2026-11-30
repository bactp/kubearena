# Hints
1. With the API server gone, ask the runtime instead: `sudo crictl pods` lists the pod sandboxes the kubelet started, `sudo crictl ps -a --name kube-apiserver` lists every attempt to run the container including the exited ones (newest first), with their state.
2. `sudo crictl logs <container id>` prints the last words of an exited container, which name the file it could not open; `sudo crictl inspect <id>` (add `-o json | jq .status`) shows its `exitCode`, its image and when it started and finished.
3. The flag in `/etc/kubernetes/manifests/kube-apiserver.yaml` that points at the missing file belongs to the client CA; the cluster's CA certificate is in `/etc/kubernetes/pki`. Correct the flag (do not create the missing file); the kubelet recreates the pod by itself within a minute.
