# Must FAIL: the kubelet is restarted without changing anything; it still dials the wrong port.
@w-1 systemctl restart kubelet
@w-1 sleep 40
