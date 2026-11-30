The `{{app}}` backend in namespace `{{ns}}` was moved from an old virtual machine into the cluster: Deployment `{{app}}` runs and its pods are Ready. Requests to the Service `{{app}}` (`http://{{app}}.{{ns}}.svc.cluster.local/`) do not reach it.

Repair the Service so that every request reaches the pods of the Deployment, and keeps doing so when those pods are replaced: the Service must select them by their `app={{app}}` label.

Do not delete or recreate the Service: clients have its ClusterIP configured. Do not change the Deployment.
