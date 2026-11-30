A team runs its own DNS server for the zone `{{zone}}` inside the cluster: Deployment and Service `resolver` in namespace `{{ns}}-dns`. Cluster DNS (CoreDNS in `kube-system`) was set up to send queries for that zone to it, and pods resolved names such as `{{h1}}.{{zone}}` until the team redeployed its DNS server this morning. Since then those lookups fail; everything else resolves.

Repair the cluster DNS configuration so that every pod resolves names in `{{zone}}` through the team's server again, and so that it keeps working the next time the server's pods are replaced or rescheduled.

Constraints:
- Do not change anything in `{{ns}}-dns`; the zone data belongs to the team.
- Keep forwarding of all other names to the node's resolver (`/etc/resolv.conf`) and keep the `kube-dns` Service as it is.
