# Must FAIL: the scheduler credential is renewed on disk but the running scheduler is never restarted.
@cp-1 kubeadm certs renew scheduler.conf
@cp-1 sleep 40
