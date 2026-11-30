# Must FAIL: the kubelet is restarted and enabled again, but the certificate link still dangles.
@w-1 systemctl enable kubelet
@w-1 systemctl restart kubelet
@w-1 sleep 30
