In namespace `{{ns}}`, the `{{app}}` application runs on worker `w-1` only (its Deployment is pinned there on purpose; keep it that way). It is published by the Service `{{app}}`, type NodePort, node port `{{np}}`.

Users report that it works only from some places:
- the `monitor` pod (it runs on the control-plane node `cp-1`) gets no answer from `http://{{app}}.{{ns}}.svc.cluster.local/`, while pods on `w-1` do;
- from your workstation, `http://w-1:{{np}}/` answers but `http://cp-1:{{np}}/` does not.

Make the application reachable through the Service from pods on every node and through node port `{{np}}` on every node.

Constraints: do not change the Deployments (placement and pod templates stay as they are), keep the Service's name, ClusterIP, type and node port.
