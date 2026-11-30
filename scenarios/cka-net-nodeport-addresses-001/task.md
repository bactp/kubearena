In namespace `{{ns}}`, the `{{app}}` application is published by the Service `{{app}}` of type NodePort on node port `{{np}}`. Pods in the cluster reach it through the Service without problems, but since a colleague "hardened the cluster's network configuration" last week, `http://cp-1:{{np}}/` from your workstation gets no answer. Nobody changed the Service or the application.

Find the cause and make the application reachable again on node port `{{np}}` at the node's address, for clients outside the cluster such as your workstation.

Constraints: do not change the Service or the Deployments; do not delete or edit the DaemonSet of the component at fault (restarting its pods is fine) and do not delete its configuration objects.
