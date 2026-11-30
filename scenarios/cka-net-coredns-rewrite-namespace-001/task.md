The `{{old}}` team moved all of its Services from namespace `{{old}}` to the new namespace `{{old}}-v2` (same Service names, new addresses), and namespace `{{old}}` has been deleted. Many applications in other namespaces, including the `client` Deployment in `{{ns}}`, still call the old names, for example `http://{{svc}}.{{old}}.svc.cluster.local/` or `http://gateway.{{old}}/`, and now fail to resolve them.

Until every application is updated, make the cluster DNS (CoreDNS in `kube-system`) answer **any** name `<service>.{{old}}.svc.cluster.local` with the address of the Service of the same name in `{{old}}-v2`, for every pod in the cluster. It must also work for Services that the team adds to `{{old}}-v2` later, without another DNS change.

Use the CoreDNS `rewrite` plugin (documented on coredns.io) in the Corefile: a regular expression on the query name that keeps the service part and swaps the namespace part, with an `answer name` rule so that the reply carries the name the client asked for. Anchor the expression so that names already in `{{old}}-v2` are left alone.

Constraints:
- Do not re-create namespace `{{old}}`.
- Do not change the applications (no per-pod DNS settings or `/etc/hosts` entries).
- Everything that resolves today must keep resolving, in particular names in `{{old}}-v2` itself and `kubernetes.default.svc.cluster.local`; keep forwarding of other names to `/etc/resolv.conf`.
