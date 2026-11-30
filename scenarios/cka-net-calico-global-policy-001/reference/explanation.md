# A Calico global policy that kubectl get networkpolicy does not show

## Root cause
Calico enforces its own policy resources next to Kubernetes NetworkPolicies. The cluster-wide `GlobalNetworkPolicy` `isolate-guests` (stored as `globalnetworkpolicies.crd.projectcalico.org`) applies to every pod of `{{ns}}` with `order: 10`, so it is evaluated before any Kubernetes NetworkPolicy (those get order 1000). Its first rule denies traffic from namespaces selected by `kubernetes.io/metadata.name starts with '{{ns}}'`. The prefix matches `{{ns}}-guest` as intended, but also `{{ns}}` and `{{ns}}-batch`, so the frontend and the reports pods are dropped. Pod IP or Service, same node or another: it is all the same rule.

## Fix
Edit the selector so that it matches guest namespaces only:
`kubectl patch globalnetworkpolicies.crd.projectcalico.org isolate-guests --type json -p '[{"op":"replace","path":"/spec/ingress/0/source/namespaceSelector","value":"kubernetes.io/metadata.name ends with '"'"'-guest'"'"'"}]'`
`kubernetes.io/metadata.name == '{{ns}}-guest'` also satisfies the checks.

## What the verifier checks
frontend ({{ns}}), reports ({{ns}}-batch) and the verifier's probe pod reach `{{app}}` through its Service; the visitor pod in `{{ns}}-guest` stays blocked. The global policy keeps its UID, selector and types; the Deployments, the Service, namespace labels and the calico-node DaemonSet are unchanged.

## Why shortcuts fail
Deleting the policy lets the guest namespace in. A Kubernetes NetworkPolicy that allows the clients changes nothing: the Calico policy has a lower order and its Deny rule matches first. Exempting only `{{ns}}` leaves `{{ns}}-batch` blocked.
