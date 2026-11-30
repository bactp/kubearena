# Wrong cluster domain in the Corefile

## Root cause
The Corefile's `kubernetes` plugin serves `cluster.lcl` rather than `cluster.local`, so `*.svc.cluster.local` answers NXDOMAIN even though the CoreDNS pods are Running and the `kube-dns` Service has endpoints.

## Approach
1. `nslookup` from a pod answers NXDOMAIN (the server is reachable, it just does not serve the domain): read the `coredns` ConfigMap and spot `cluster.lcl` in the `kubernetes` line.
2. Patch the Corefile (the whole file is one ConfigMap key, so the patch carries the full text) with `cluster.local`.
3. CoreDNS has the `reload` plugin and picks the change up within about 30 s; `rollout restart deployment/coredns` makes it immediate.

## What the verifier checks
`nslookup kubernetes.default.svc.cluster.local` from a probe pod returns 10.96.0.1; `kube-dns` has a ready endpoint on port 53; the Corefile still contains `forward . /etc/resolv.conf`; the `kube-dns` UID and ClusterIP are unchanged.

## Why shortcuts fail
Restarting CoreDNS without changing the Corefile keeps serving the wrong domain; dropping the `forward` line breaks resolution of external names and is rejected.
