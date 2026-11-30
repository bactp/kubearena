# Must FAIL: the flag is corrected and the kubelet restarted, but the existing Node object keeps its old label; the pods stay Pending.
@w-1 sed -i 's/--node-labels=tier=batch/--node-labels=tier=web/' /var/lib/kubelet/kubeadm-flags.env
@w-1 systemctl restart kubelet
@w-1 sleep 30
