# Must FAIL: the line is removed from the file but the kubelet is not restarted; the node keeps its old capacity.
@w-1 sed -i '/^maxPods:/d' /var/lib/kubelet/config.yaml
@w-1 sleep 30
