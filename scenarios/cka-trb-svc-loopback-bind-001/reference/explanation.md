# Server bound to loopback

## Approach
Every Kubernetes-level object is consistent: the selector matches, the endpoints carry both pod IPs on port {{port}}, and the pods are Ready because their exec readiness probe calls `127.0.0.1` from inside the container. The traffic from the Service arrives at the pod IP, where nothing listens: the server was started with `BIND_ADDRESS=127.0.0.1` (its log says `serving ... on 127.0.0.1:{{port}}`). Setting `BIND_ADDRESS=0.0.0.0` (all interfaces) rolls out new pods that accept connections on the pod IP.

## What the verifier checks
Six requests from the platform's probe pod to the Service name all return the page; the Deployment has rolled out with two ready replicas and two ready endpoints. Guards: the Service (UID and spec) is unchanged, and the Deployment keeps its replica count, image, command and readiness probe.

## Why shortcuts fail
`localhost` is the loopback interface again (and this server does not even accept a host name there). Changing the Service's targetPort sends the traffic to a port nothing listens on and modifies the Service. Switching the probe to a TCP check on the pod IP only turns the pods NotReady, which removes the endpoints.
