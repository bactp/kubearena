In namespace `{{ns}}`, the `{{app}}` application (Deployment with 3 replicas, Service `{{app}}`, port 80) keeps each user's shopping cart in the memory of the replica that served the user's first request. Because the Service spreads requests over all replicas, carts keep "disappearing".

Without changing the application, configure the Service `{{app}}` so that:
- every client keeps being sent to the same replica, based on the client's IP address, for **{{timeout}} seconds** after its last request (exactly that long);
- the application is also reachable from outside the cluster on port `{{np}}` of the nodes (for example `http://cp-1:{{np}}/` from your workstation), with the same per-client stickiness.

Keep 3 replicas, and keep the Service's name and ClusterIP (do not delete and re-create it).
