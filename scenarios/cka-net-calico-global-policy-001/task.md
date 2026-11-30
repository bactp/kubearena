In namespace `{{ns}}`, the `{{app}}` application (Service `{{app}}`, port 80) runs on worker `w-1`. Since this morning no pod reaches it any more: the `frontend` pod in `{{ns}}` and the `reports` pod in `{{ns}}-batch` (both on `cp-1`) time out, also when they connect to the `{{app}}` pod's IP address directly. The pod is Ready, the Service has an endpoint, and the nodes are Ready.

The network team's rule for this cluster: pods in namespaces whose name ends in `-guest` (such as `{{ns}}-guest`) must not be able to connect to any pod in `{{ns}}`. Every other pod in the cluster may connect.

Find what blocks the traffic and correct it so that the rule above holds: `frontend`, `reports` and pods in other namespaces reach `{{app}}`, and the `visitor` pod in `{{ns}}-guest` stays blocked.

Constraints: correct the existing configuration object in place (do not delete or re-create it); do not change the Deployments, the Service, namespace labels or the network plugin's DaemonSet.
