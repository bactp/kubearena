# Must FAIL: the runtime starts and the node turns Ready, but the stock configuration has SystemdCgroup = false (kubelet and runtime disagree on the cgroup driver).
@w-1 containerd config default > /etc/containerd/config.toml
@w-1 systemctl restart containerd
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
