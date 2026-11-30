# Hints
1. The pod is Ready and has an endpoint, and the symptom is the same for any client node. `kubectl get networkpolicy -A` is not the only place where traffic rules can live: the cluster's network plugin has its own policy resources.
2. Look at the Calico resources: `kubectl api-resources | grep projectcalico`, then `kubectl get globalnetworkpolicies.crd.projectcalico.org -o yaml`. Calico policies with a lower `order` are evaluated before Kubernetes NetworkPolicies.
3. The Deny rule's `namespaceSelector` uses `starts with '{{ns}}'`, which also matches `{{ns}}` and `{{ns}}-batch`. Make it match only guest namespaces, e.g. `kubernetes.io/metadata.name ends with '-guest'`.
