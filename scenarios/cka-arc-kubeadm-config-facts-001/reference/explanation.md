# Reading kubeadm's stored configuration

## Approach
`kubeadm init` stores the cluster configuration in `kube-system/kubeadm-config` (key `ClusterConfiguration`) and the kubelet configuration shared by all nodes in `kube-system/kubelet-config` (key `kubelet`). The values asked for are in `.kubernetesVersion`, `.networking.{serviceSubnet,podSubnet,dnsDomain}`, `.etcd.local.dataDir` and in the kubelet document `.clusterDNS[0]` and `.cgroupDriver`. The candidate reads them and records them in a ConfigMap.

## What the verifier checks
For each of the seven keys the verifier recomputes the value from the live kubeadm ConfigMaps on `cp-1` (with `yq`) and compares it with the candidate's ConfigMap; an empty or missing value fails. Guards: the pod subnet and the cgroup driver in the kubeadm ConfigMaps are as installed, so editing the source to fit a wrong answer does not help.

## Why shortcuts fail
Typing documentation defaults gets the pod subnet (and usually the version) wrong; a record with a key left out fails its key.
