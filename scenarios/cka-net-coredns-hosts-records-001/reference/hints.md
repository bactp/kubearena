# Hints
1. Cluster-wide names come from CoreDNS. Its configuration is the `Corefile` key of the `coredns` ConfigMap in `kube-system`.
2. CoreDNS has a plugin that serves records written in hosts-file format, inline in the Corefile.
3. Add a `hosts { ... }` block with both records to the `.:53` server block and end it with `fallthrough`, so that names the block does not know go on to the next plugins. CoreDNS reloads the file on its own within a minute or two, or restart the Deployment.
