# A stub domain that pointed at a pod

## Root cause
The Corefile starts with a server block for `{{zone}}` that forwards to a pod IP of the team's DNS server. The team redeployed it, the pod got a new address, and CoreDNS now forwards to an address where nothing answers: queries for the zone time out (SERVFAIL). Other names use the `.:53` block and still work.

## Fix
Forward the stub domain to the Service, whose ClusterIP stays the same when pods are replaced:
```
{{zone}}:53 {
    errors
    cache 30
    forward . <ClusterIP of resolver.{{ns}}-dns>
}
```
`forward` takes addresses, not names, so the ClusterIP is written in. CoreDNS picks the change up by itself after the ConfigMap volume refreshes, or at once after `kubectl -n kube-system rollout restart deployment/coredns`.

## What the verifier checks
Both names of the zone resolve from the verifier's probe pod and from a pod in `{{ns}}`; the Corefile contains the Service's ClusterIP; `kubernetes.default` still resolves; the `.:53` block still forwards to `/etc/resolv.conf`; kube-dns and everything in `{{ns}}-dns` are unchanged.

## Why shortcuts fail
Pointing at the new pod IP works only until the next redeploy (the Service address is not in the Corefile). Copying the team's records into CoreDNS answers today, but the zone is no longer served by its owner. Forwarding everything to the team's server drops forwarding to the node's resolver. Restarting CoreDNS alone reloads the same stale address.
