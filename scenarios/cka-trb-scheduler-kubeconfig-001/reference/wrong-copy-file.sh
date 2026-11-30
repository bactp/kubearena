# Must FAIL: the kubeconfig is copied to the wrong path on the host; the pod only mounts the original file, so it still crash-loops.
@cp-1 cp /etc/kubernetes/scheduler.conf {{badpath}}
@cp-1 systemctl restart kubelet
@cp-1 sleep 40
