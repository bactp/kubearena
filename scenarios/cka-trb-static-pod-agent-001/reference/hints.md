# Hints
1. A static pod is started by the kubelet from a file; if it does not show up, the kubelet's own log is where it complains. `ssh w-1`, `sudo journalctl -u kubelet -n 40` (look for 'manifest').
2. The kubelet cannot parse the manifest in `/etc/kubernetes/manifests`: compare the indentation of the lines under `containers:`. Once it parses, the pod appears in the API.
3. Indent the `image:` line under the `- name: agent` item like its siblings. The kubelet picks up the change by itself.
