In namespace `{{ns}}`, the `{{app}}` application runs on worker `w-1` behind the Service `{{app}}` (ClusterIP `10.96.{{oct}}.80`, port 80). After a colleague "simplified the pod network configuration" through the Kubernetes API, pods on one node can no longer reach pods on another node: the `checkout` pod on `cp-1` gets no answer from `{{app}}`, while the `worker` pod on `w-1` still does. Nodes are Ready and nothing was changed on the machines.

Background: the network that connects the nodes (virtual machines) only delivers packets addressed to the nodes' own IP addresses, and it drops IP-in-IP packets (IP protocol 4).

Repair the cluster network plugin's configuration so that pods on different nodes reach each other again.

Constraints: fix the existing pod address pool (do not add or delete pools, do not change its CIDR or NAT setting), do not edit the network plugin's DaemonSet, and do not change the Deployments or the Service.
