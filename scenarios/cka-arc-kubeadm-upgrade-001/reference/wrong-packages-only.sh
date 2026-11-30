# Must FAIL: the three packages are upgraded (and held) and kubelet restarted, but kubeadm upgrade apply never runs:
# the control plane is still v1.35.9.
@cp-1 echo 'deb [trusted=yes] file:/opt/k8s-mirror/v1.36 ./' > /etc/apt/sources.list.d/k8s-mirror.list
@cp-1 apt-get update -o Dir::Etc::sourcelist=sources.list.d/k8s-mirror.list -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0
@cp-1 apt-mark unhold kubeadm kubelet kubectl && DEBIAN_FRONTEND=noninteractive apt-get install -y kubeadm=1.36.5-1.1 kubelet=1.36.5-1.1 kubectl=1.36.5-1.1 && apt-mark hold kubeadm kubelet kubectl
@cp-1 systemctl daemon-reload && systemctl restart kubelet
@cp-1 sleep 30
