# Must FAIL: the kubelet is restarted, the runtime stays down.
@w-1 systemctl restart kubelet
@w-1 sleep 20
