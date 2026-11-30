# Node ports limited to addresses the node does not have

## Root cause
`nodePortAddresses` in the kube-proxy configuration (ConfigMap `kube-system/kube-proxy`, key `config.conf`) restricts the local IP addresses on which kube-proxy serves node ports. It was set to `{{mgmt}}`, a range none of the node's addresses belongs to, so no address accepts node port traffic any more. ClusterIP traffic is not affected, which is why pods still reach the Service.

## Fix
Set `nodePortAddresses` back to `null` (all local addresses; `primary` or a range that contains the node's address also work), then restart kube-proxy so it reads the file:
```
kubectl -n kube-system edit configmap kube-proxy
kubectl -n kube-system rollout restart daemonset/kube-proxy
```

## What the verifier checks
Three requests from base to `cp-1:{{np}}` return the page; the ConfigMap no longer contains `{{mgmt}}`; a pod still reaches the Service by name; kube-proxy is rolled out; the kube-proxy DaemonSet's pod spec, the ConfigMap's identity, the Deployment and the Service are unchanged.

## Why shortcuts fail
Restarting kube-proxy alone reloads the same setting. A hostPort on the application answers on the node, but changes the Deployment and does not repair node ports for other Services. Overriding the setting with a flag in the DaemonSet edits the component, which the task forbids.
