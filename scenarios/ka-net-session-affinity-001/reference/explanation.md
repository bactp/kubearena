# Session affinity by client IP on a NodePort Service

## Approach
`spec.sessionAffinity: ClientIP` makes kube-proxy remember which endpoint a client IP was sent to and keep sending it there; `spec.sessionAffinityConfig.clientIP.timeoutSeconds` sets how long the memory lasts after the last request (default 10800 s, maximum 86400 s). Changing `type` to `NodePort` with `nodePort: {{np}}` publishes the Service on every node; for traffic that arrives on the node port, the affinity key is the external client's address (base), so the workstation also sticks to one replica.

```
kubectl -n {{ns}} patch service {{app}} --type merge -p '{"spec":{"type":"NodePort","ports":[{"name":"http","protocol":"TCP","port":80,"targetPort":{{port}},"nodePort":{{np}}}],"sessionAffinity":"ClientIP","sessionAffinityConfig":{"clientIP":{"timeoutSeconds":{{timeout}}}}}}'
```

## What the verifier checks
The Service has `ClientIP` affinity with timeout {{timeout}}, type NodePort and node port {{np}}; 20 requests from the shopper pod and 20 requests from base to `cp-1:{{np}}` each reach exactly one replica; the Service still has 3 ready endpoints; the Deployment and the Service's UID, ClusterIP, selector and ports are unchanged.

## Why shortcuts fail
Leaving the default timeout does not meet the requirement. Publishing the node port without affinity keeps spreading requests. Scaling the Deployment to one replica makes every request land on one pod but breaks the replica requirement.
