# Must FAIL: kubeadm is upgraded and the control plane is upgraded with it, but kubelet and kubectl stay at 1.35.9.
@cp-1 echo 'deb [trusted=yes] file:/opt/k8s-mirror/v1.36 ./' > /etc/apt/sources.list.d/k8s-mirror.list
@cp-1 apt-get update -o Dir::Etc::sourcelist=sources.list.d/k8s-mirror.list -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0
@cp-1 apt-mark unhold kubeadm && DEBIAN_FRONTEND=noninteractive apt-get install -y kubeadm=1.36.5-1.1 && apt-mark hold kubeadm
@cp-1 rm -f /root/kubeadm-upgrade.log; setsid nohup bash -c 'kubeadm upgrade apply v1.36.5 -y > /root/kubeadm-upgrade.log 2>&1; echo "rc=$?" >> /root/kubeadm-upgrade.log' > /dev/null 2>&1 < /dev/null &
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
@cp-1 timeout 110 bash -c 'until grep -q "^rc=" /root/kubeadm-upgrade.log 2>/dev/null; do sleep 5; done'
