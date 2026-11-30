In namespace `{{ns}}`, the `{{app}}` application runs on worker `w-1` behind the Service `{{app}}` (ClusterIP `10.96.{{oct}}.80`, port 80). Since a host hardening change on the worker this morning, the `frontend` pod, which runs on the control-plane node `cp-1`, gets no answer from it. The `cache` pod, which runs on `w-1` itself, still does. The Kubernetes objects were not changed.

Find the cause on the nodes (`ssh w-1` or `ssh cp-1`, you have sudo there) and remove it, so that pods on other nodes reach `{{app}}` again and the problem does not come back when `w-1` restarts.

Do not change the Deployments or the Service, and do not reconfigure the cluster's network plugin.
