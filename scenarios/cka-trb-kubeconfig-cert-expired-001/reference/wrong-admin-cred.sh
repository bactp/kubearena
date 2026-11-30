# Must FAIL: the administrator's kubeconfig is put in place of the scheduler's: it works, but it hands admin credentials to a component.
@cp-1 cp /etc/kubernetes/admin.conf /etc/kubernetes/scheduler.conf
@cp-1 crictl rm -f $(crictl ps --name kube-scheduler -q)
@cp-1 sleep 40
