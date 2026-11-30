# A LoadBalancer Service without node ports

## Root cause
`{{app}}-lb` has `allocateLoadBalancerNodePorts: false`. That field exists for load balancers that send traffic straight to pod IPs; with it, the API server allocates no node port, and kube-proxy opens nothing on the nodes. With no load-balancer implementation in the cluster, the external IP stays `<pending>`, so there is no way into the application from outside.

## Fix
```
kubectl -n {{ns}} patch service {{app}}-lb --type merge -p \
  '{"spec":{"allocateLoadBalancerNodePorts":true,"ports":[{"name":"http","protocol":"TCP","port":80,"targetPort":{{port}},"nodePort":{{np}}}]}}'
```
The type stays LoadBalancer, so a load balancer installed later still provisions an external IP. Every node now forwards port `{{np}}` to the pods.

## What the verifier checks
From the workstation `base`, `curl http://cp-1:{{np}}/` returns the application's page. The Service is still type LoadBalancer with the same UID, ClusterIP and selector; it is the only Service in the namespace; the Deployment is unchanged.

## Why shortcuts fail
Changing the type to NodePort opens the port but gives up the load balancer. Turning allocation on without naming the port yields a random port, not `{{np}}`. A second Service violates the constraint.
