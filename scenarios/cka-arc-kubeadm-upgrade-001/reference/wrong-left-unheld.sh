# Must FAIL: a complete upgrade, but the packages are left unheld (an unattended apt upgrade could move them).
@cp-1 echo 'deb [trusted=yes] file:/opt/k8s-mirror/v1.36 ./' > /etc/apt/sources.list.d/k8s-mirror.list
@cp-1 apt-get update -o Dir::Etc::sourcelist=sources.list.d/k8s-mirror.list -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0
@cp-1 apt-mark unhold kubeadm && DEBIAN_FRONTEND=noninteractive apt-get install -y kubeadm=1.36.5-1.1
@cp-1 kubeadm version -o short && kubeadm upgrade plan v1.36.5 2>&1 | tail -20
@cp-1 rm -f /root/kubeadm-upgrade.log; setsid nohup bash -c 'kubeadm upgrade apply v1.36.5 -y > /root/kubeadm-upgrade.log 2>&1; echo "rc=$?" >> /root/kubeadm-upgrade.log' > /dev/null 2>&1 < /dev/null &
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
@cp-1 tail -3 /root/kubeadm-upgrade.log; grep -q '^rc=0' /root/kubeadm-upgrade.log
kubectl drain cp-1 --ignore-daemonsets --delete-emptydir-data --timeout=50s
@cp-1 apt-mark unhold kubelet kubectl && DEBIAN_FRONTEND=noninteractive apt-get install -y kubelet=1.36.5-1.1 kubectl=1.36.5-1.1
@cp-1 systemctl daemon-reload && systemctl restart kubelet
@cp-1 timeout 110 bash -c 'until [ "$(kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get node cp-1 -o jsonpath={.status.nodeInfo.kubeletVersion} 2>/dev/null)" = v1.36.5 ]; do sleep 3; done'
@cp-1 sleep 20; timeout 90 bash -c 'until kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s get --raw /readyz >/dev/null 2>&1 && kubectl --kubeconfig /etc/kubernetes/admin.conf --request-timeout=10s -n kube-system get cm kubeadm-config >/dev/null 2>&1; do sleep 3; done'
kubectl uncordon cp-1
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
