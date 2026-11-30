# IP forwarding on a node

## Approach
Pod traffic on `w-1` is routed by the host (every pod is on its own virtual interface), including traffic from one pod to another on the same node. With `net.ipv4.ip_forward = 0` the kernel drops it: the Service's ClusterIP is translated by kube-proxy, but the packet between the two pod interfaces is never forwarded, and the client's readiness probe, which queries the Service, fails. `sysctl net.ipv4.ip_forward` shows 0; `grep -rn ip_forward /etc/sysctl.d` shows the file that sets it at boot. Both the live value and the file must be corrected (`sysctl --system` applies the file).

## What the verifier checks
The live value is 1, the file says 1, and the client Deployment rolls out Ready. Guards: neither Deployment was edited (the probe is the evidence), the bridge settings in the file are unchanged.

## Why shortcuts fail
`sysctl -w` alone is undone by the file at the next boot. Removing the readiness probe makes the pod Ready without fixing the network, and the unchanged-spec guard fails.
