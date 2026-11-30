# Must FAIL: the link is pointed at the kubelet's serving certificate, which holds no private key and is not a client identity.
@w-1 ln -sfn /var/lib/kubelet/pki/kubelet.crt /var/lib/kubelet/pki/kubelet-client-current.pem
@w-1 systemctl restart kubelet
@w-1 sleep 30
