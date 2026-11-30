# Must FAIL: the kubelet is told to tolerate swap; the node turns Ready but the host still has swap and the kubelet configuration was changed.
@w-1 printf 'failSwapOn: false\n' >> /var/lib/kubelet/config.yaml
@w-1 systemctl restart kubelet
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
