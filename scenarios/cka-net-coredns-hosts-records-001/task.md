Two machines outside the cluster have no DNS records anywhere, but applications in the cluster are configured to call them by name:

| name | address |
|---|---|
| `{{h1}}.{{zone}}` | `10.{{oct}}.7.10` |
| `{{h2}}.{{zone}}` | `10.{{oct}}.7.20` |

Make these two names resolvable to those addresses for **every pod in the cluster**, present and future, through the cluster DNS service (CoreDNS in `kube-system`). Do not edit the workloads (no per-pod `/etc/hosts` entries).

Everything that resolves today must keep resolving, for example `kubernetes.default.svc.cluster.local` and `inventory.{{ns}}.svc.cluster.local`. Keep forwarding of other names to the node's resolver (`/etc/resolv.conf`) as it is.
