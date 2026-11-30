# Hints
1. Is CoreDNS itself running, and does the `kube-dns` Service have endpoints? If yes, the DNS server is reachable but answers NXDOMAIN: it is not serving that domain.
2. Read the `coredns` ConfigMap (key `Corefile`) and look at the `kubernetes` line.
3. Correct the domain in the `kubernetes` line of the Corefile to `cluster.local`. Restart CoreDNS or wait for the reload.
