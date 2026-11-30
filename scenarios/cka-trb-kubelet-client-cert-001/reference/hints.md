# Hints
1. `sudo systemctl status kubelet` and `sudo journalctl -u kubelet --no-pager | tail -n 40` on `w-1`: the last message is about a bootstrap kubeconfig, but look at the lines just before it. Which file does the kubelet fail to read?
2. The kubeconfig (`/etc/kubernetes/kubelet.conf`) names `/var/lib/kubelet/pki/kubelet-client-current.pem` as client certificate and key. `ls -l /var/lib/kubelet/pki` shows what that name really is.
3. Certificate rotation keeps dated files (`kubelet-client-<date>.pem`) and points the `-current` link at the newest. Repoint the link to the dated file that exists (`sudo ln -sfn ...`), check it with `openssl x509 -noout -subject -enddate`, then restart the kubelet.
