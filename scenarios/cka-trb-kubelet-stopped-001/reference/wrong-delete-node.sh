# Must FAIL: kubelet repaired, but the node object was deleted and re-registered (new UID).
@w-1 systemctl unmask kubelet
@w-1 systemctl enable --now kubelet
kubectl delete node w-1
@w-1 systemctl restart kubelet
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
