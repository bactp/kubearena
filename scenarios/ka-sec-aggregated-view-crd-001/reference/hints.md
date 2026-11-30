# Hints
1. `kubectl get clusterrole view -o yaml` has no rules of its own to edit: look at its `aggregationRule` and at `kubectl get clusterrole -l rbac.authorization.k8s.io/aggregate-to-view=true`.
2. Built-in roles such as `view` collect rules from every ClusterRole that carries a matching label. Create a new ClusterRole holding only the read verbs for the custom resource and give it that label; the controller merges its rules in.
3. `kubectl create clusterrole beacon-view --verb=get,list,watch --resource=beacons.{{grp}}.kubearena.example`, then `kubectl label clusterrole beacon-view rbac.authorization.k8s.io/aggregate-to-view=true`. Aggregation takes a few seconds.
