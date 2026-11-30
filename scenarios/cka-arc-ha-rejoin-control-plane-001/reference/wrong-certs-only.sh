# Must FAIL: certificates uploaded and a token created, but nobody runs the join on cp-3.
@cp-1 kubeadm init phase upload-certs --upload-certs --certificate-key 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef >/dev/null
@cp-1 kubeadm token create abcdef.0123456789abcdef --ttl 1h
