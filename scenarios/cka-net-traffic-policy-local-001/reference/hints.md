# Hints
1. The Service has endpoints and pods on `w-1` reach it. What is different for a client on `cp-1`? Look at where the endpoints run (`kubectl get pods -o wide`) and at the full Service spec.
2. Two Service fields can restrict traffic to endpoints on the node where the traffic arrives: one for in-cluster clients, one for traffic from outside (node ports, load balancers).
3. Set `internalTrafficPolicy` and `externalTrafficPolicy` to `Cluster`.
