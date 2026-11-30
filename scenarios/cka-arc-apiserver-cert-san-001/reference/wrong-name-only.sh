# Must FAIL: only the DNS name is added; the address is missing from the reissued certificate.
@cp-1 rm /etc/kubernetes/pki/apiserver.crt /etc/kubernetes/pki/apiserver.key
@cp-1 kubeadm init phase certs apiserver --kubernetes-version "$(kubeadm version -o short)" --apiserver-cert-extra-sans {{altname}}
@cp-1 sleep 30
