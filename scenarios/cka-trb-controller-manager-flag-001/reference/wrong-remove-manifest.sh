# Must FAIL: the manifest is moved out of the static pod directory; there is no controller manager at all.
@cp-1 mv /etc/kubernetes/manifests/kube-controller-manager.yaml /root/kcm.yaml.old
@cp-1 systemctl restart kubelet
