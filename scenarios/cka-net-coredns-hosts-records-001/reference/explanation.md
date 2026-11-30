# Static records in CoreDNS

## Approach
Every pod sends its queries to the kube-dns Service, so a record added to CoreDNS reaches all pods, including future ones. The `hosts` plugin serves records in `/etc/hosts` syntax inline:
```
    hosts {
       10.{{oct}}.7.10 {{h1}}.{{zone}}
       10.{{oct}}.7.20 {{h2}}.{{zone}}
       fallthrough
    }
```
Put it into the `.:53` block of the `Corefile` in ConfigMap `kube-system/coredns`. The `reload` plugin picks the change up once the kubelet has refreshed the mounted file (up to about two minutes); `kubectl -n kube-system rollout restart deployment/coredns` makes it immediate. A separate server block for the zone (`{{zone}}:53 { hosts {...} }`) also works.

## What the verifier checks
Both names resolve to their addresses from the verifier's probe pod and from the scanner pod; `kubernetes.default.svc.cluster.local` and `inventory.{{ns}}.svc.cluster.local` still resolve; CoreDNS is rolled out; the Corefile still forwards to `/etc/resolv.conf`; the kube-dns Service and the scanner Deployment are unchanged.

## Why shortcuts fail
`hostAliases` only changes `/etc/hosts` in the pods of one workload; cluster DNS still has no record, and the workload guard fails. A `coredns-custom` ConfigMap is a convention of some managed distributions: the kubeadm CoreDNS does not import it, so nothing changes. `fallthrough` is kept in the reference solution as the documented way to let unknown names continue to the `kubernetes` and `forward` plugins.
