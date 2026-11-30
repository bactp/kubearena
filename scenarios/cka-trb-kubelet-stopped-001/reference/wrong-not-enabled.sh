# Must FAIL: the node is Ready again, but the unit is not enabled (gone after a restart of the machine).
@w-1 systemctl unmask kubelet
@w-1 systemctl start kubelet
kubectl wait --for=condition=Ready node/w-1 --timeout=150s
