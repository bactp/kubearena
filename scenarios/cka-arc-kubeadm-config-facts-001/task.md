Document how this cluster was installed. In namespace `{{ns}}`, create a ConfigMap named `{{cm}}` with exactly these keys, each holding the value the cluster is actually configured with (read it from the configuration that kubeadm stored in the cluster, not from memory or from the documentation's defaults):

- `kubernetesVersion`: the Kubernetes version of the cluster configuration;
- `serviceSubnet` and `podSubnet`: the service and pod network CIDRs;
- `dnsDomain`: the cluster DNS domain;
- `etcdDataDir`: the data directory of the local etcd;
- `kubeletClusterDNS`: the first cluster DNS address in the kubelet configuration;
- `cgroupDriver`: the cgroup driver in the kubelet configuration.

You may use `kubectl` from `base` and, if you like, the control-plane node `cp-1` (`ssh cp-1`).
