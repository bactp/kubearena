# Must FAIL: the credential of the controller manager is renewed instead of the scheduler's.
@cp-1 kubeadm certs renew controller-manager.conf
@cp-1 crictl rm -f $(crictl ps --name kube-scheduler -q)
