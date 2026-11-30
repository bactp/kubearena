# Must FAIL: the certificate directory is emptied in the hope that the kubelet re-creates it; there is no bootstrap token, so it cannot.
@w-1 rm -rf /var/lib/kubelet/pki/*
@w-1 systemctl restart kubelet
@w-1 sleep 30
