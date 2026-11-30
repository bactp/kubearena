# Hints
1. The backend is fine and other pods resolve Service names, so look at what is different about the client. `kubectl exec deployment/client -- cat /etc/resolv.conf` shows its resolver settings.
2. Compare that file with the one in a healthy pod (the backend). The client's pod spec overrides DNS settings; `kubectl explain pod.spec.dnsPolicy` lists the policies and what each one does.
3. Set dnsPolicy to `ClusterFirst` (the default for normal pods) and drop the custom `dnsConfig`. `Default` is not the same thing: it uses the node's resolver, which knows nothing about cluster Services.
