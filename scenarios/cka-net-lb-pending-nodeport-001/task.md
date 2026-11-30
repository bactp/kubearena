The `{{app}}` application in namespace `{{ns}}` is published with the Service `{{app}}-lb` of type `LoadBalancer`. This cluster has no load-balancer implementation yet, so the Service's external IP stays `<pending>`.

Until a load balancer is installed, users reach the application through a node port of that same Service: they were told to use port **{{np}}** on any node address, for example `http://cp-1:{{np}}/` from your workstation. Nothing answers there.

Make the application reachable at port `{{np}}` of the nodes.

Constraints:
- Keep the Service `{{app}}-lb` as type `LoadBalancer`, with its name and ClusterIP (do not delete and re-create it), so that it gets an external IP once a load balancer exists.
- Do not create other Services and do not change the Deployment.
