# A node without CNI configuration

## Approach
The container runtime takes its pod network configuration from `/etc/cni/net.d`. With no file there, the kubelet reports the network plugin as not ready and the node NotReady, and new pods cannot get a sandbox. The file is not hand-written: the network plugin's DaemonSet pod (Calico's `install-cni` step) writes `10-calico.conflist` and its credentials when it starts. Recreating the DaemonSet pod on `w-1` restores the file, the node turns Ready, and the pinned Deployment starts.

## What the verifier checks
`10-calico.conflist` exists on `w-1` and names the calico plugin, the node is Ready, the Deployment rolls out. Guards: same Node object, not cordoned, the Deployment and the `calico-node` DaemonSet specs are unchanged.

## Why shortcuts fail
An empty file or a hand-written bridge configuration puts something in the directory but not the cluster's network configuration; the check for the Calico plugin fails and pods would not get cluster addresses.
