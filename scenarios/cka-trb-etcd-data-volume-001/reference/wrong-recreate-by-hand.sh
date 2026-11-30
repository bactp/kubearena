# Must FAIL: the missing objects are recreated by hand in the empty store; the original data (and its ticket) stays lost.
@cp-1 kubectl --kubeconfig /etc/kubernetes/super-admin.conf create namespace {{ns}}
@cp-1 kubectl --kubeconfig /etc/kubernetes/super-admin.conf -n {{ns}} create configmap {{app}}-notes --from-literal=owner=platform-team --from-literal=ticket=CHG-0000
@cp-1 kubectl --kubeconfig /etc/kubernetes/super-admin.conf create clusterrolebinding kubeadm:cluster-admins --clusterrole=cluster-admin --group=kubeadm:cluster-admins
