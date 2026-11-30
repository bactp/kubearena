# Must FAIL: the manifest is moved out of the static pod directory; the control plane stays down.
@cp-1 mv /etc/kubernetes/manifests/kube-apiserver.yaml /root/kube-apiserver.yaml.old
@cp-1 systemctl restart kubelet
