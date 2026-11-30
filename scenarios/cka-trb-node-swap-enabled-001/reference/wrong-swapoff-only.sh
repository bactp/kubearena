# Must FAIL: swap is switched off for now, the entry stays in /etc/fstab (swap returns at the next boot).
@w-1 swapoff -a
@w-1 systemctl restart kubelet
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
