# Must FAIL: the manifest is moved out of the static pod directory; there is no scheduler at all.
@cp-1 mv /etc/kubernetes/manifests/kube-scheduler.yaml /root/kube-scheduler.yaml.old
@cp-1 systemctl restart kubelet
