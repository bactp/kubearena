# Aliasing a whole namespace in CoreDNS with the rewrite plugin

## Approach
The kubeadm CoreDNS answers `<service>.<namespace>.svc.cluster.local` from the `kubernetes` plugin. The `rewrite` plugin runs before it and can change the query name. A regex rule keeps the service part and swaps the namespace:
```
rewrite stop {
   name regex ^(.*)\.{{old}}\.svc\.cluster\.local\.$ {1}.{{old}}-v2.svc.cluster.local.
   answer name ^(.*)\.{{old}}-v2\.svc\.cluster\.local\.$ {1}.{{old}}.svc.cluster.local.
}
```
`answer name` turns the name in the reply back into the name that was asked, so resolvers that check the reply accept it. Short names such as `gateway.{{old}}` work too: the pod's search list expands them to `gateway.{{old}}.svc.cluster.local`, which the rule matches. Put the block into the `.:53` server block of the Corefile in ConfigMap `kube-system/coredns`, then `kubectl -n kube-system rollout restart deployment/coredns` (or wait for `reload`).

## What the verifier checks
`gateway.{{old}}.svc.cluster.local` resolves to the new gateway ClusterIP from the probe pod; the client gets `{{svc}}-ok` from `http://{{svc}}.{{old}}.svc.cluster.local/` and `gateway-ok` from `http://gateway.{{old}}/`; names in `{{old}}-v2` and `kubernetes.default` still resolve; CoreDNS is rolled out and still forwards to `/etc/resolv.conf`; namespace `{{old}}` does not exist; the client, the new Services and kube-dns are unchanged.

## Why shortcuts fail
`rewrite name substring {{old}} {{old}}-v2` also rewrites `x.{{old}}-v2.svc...` into `x.{{old}}-v2-v2.svc...`, so the new names break. An exact rewrite for the one example name leaves `gateway` and future Services out. Re-creating namespace `{{old}}` with ExternalName Services is forbidden and must be repeated for every new Service.
