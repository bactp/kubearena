# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -ext subjectAltName
@cp-1 rm /etc/kubernetes/pki/apiserver.crt /etc/kubernetes/pki/apiserver.key
@cp-1 kubeadm init phase certs apiserver --kubernetes-version "$(kubeadm version -o short)" --apiserver-cert-extra-sans {{altname}},{{altip}}
@cp-1 timeout 150 bash -c 'until openssl s_client -connect 127.0.0.1:6443 </dev/null 2>/dev/null | openssl x509 -noout -ext subjectAltName | grep -q "{{altname}}"; do sleep 3; done'
@cp-1 timeout 200 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1; do sleep 3; done'
