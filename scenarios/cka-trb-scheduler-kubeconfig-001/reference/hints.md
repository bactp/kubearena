# Hints
1. Pods without any scheduling event are waiting for a scheduler that is not working. Which pod in kube-system is the scheduler, and what state is it in? On `cp-1` the control-plane components are static pods; the kubelet journal (`sudo journalctl -u kubelet`) and the container logs under `/var/log/pods/` explain why a container stops.
2. The scheduler's last log line is a complaint about a kubeconfig it cannot load. Compare the path in its manifest `/etc/kubernetes/manifests/kube-scheduler.yaml` with the files that exist in `/etc/kubernetes` and with the `hostPath` volume the same manifest mounts.
3. Set `--kubeconfig` back to `/etc/kubernetes/scheduler.conf` in the manifest. The kubelet recreates the pod on its own; once it is Ready the Pending pods are placed within seconds.
