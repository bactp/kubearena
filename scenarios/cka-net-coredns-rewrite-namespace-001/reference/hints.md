# Hints
1. Every pod asks CoreDNS (ConfigMap `coredns` in `kube-system`, key `Corefile`). A per-name record would not cover Services added later; you need a rule that maps a whole family of names onto another.
2. The `rewrite` plugin changes the query name before the `kubernetes` plugin answers it. With a regular expression you can keep the service part and swap the namespace part, and with an `answer name` rule the reply carries the name the client asked for.
3. Add to the `.:53` block:
   ```
   rewrite stop {
      name regex ^(.*)\.{{old}}\.svc\.cluster\.local\.$ {1}.{{old}}-v2.svc.cluster.local.
      answer name ^(.*)\.{{old}}-v2\.svc\.cluster\.local\.$ {1}.{{old}}.svc.cluster.local.
   }
   ```
   Anchor the expression: a plain substring rewrite of `{{old}}` also changes names that already contain `{{old}}-v2`. Then restart CoreDNS (or wait for `reload`).
