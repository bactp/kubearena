# Must FAIL: all three are renewed on disk but the running API server is never restarted, so it keeps serving the old certificate.
@cp-1 kubeadm certs renew apiserver
@cp-1 kubeadm certs renew apiserver-kubelet-client
@cp-1 kubeadm certs renew front-proxy-client
