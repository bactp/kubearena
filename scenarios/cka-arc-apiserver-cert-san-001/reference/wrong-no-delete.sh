# Must FAIL: kubeadm is run for the new names but the old certificate is left in place; kubeadm keeps a still-valid certificate, so nothing changes.
@cp-1 kubeadm init phase certs apiserver --kubernetes-version "$(kubeadm version -o short)" --apiserver-cert-extra-sans {{altname}},{{altip}}
@cp-1 sleep 30
