# Hints
1. kubeadm keeps the configuration it was run with in ConfigMaps of `kube-system`: `kubectl -n kube-system get configmaps | grep -e kubeadm -e kubelet`. Each holds a YAML document as the value of one key.
2. `ClusterConfiguration` in `kubeadm-config` has `kubernetesVersion`, a `networking:` block (service subnet, pod subnet, DNS domain) and an `etcd:` block. The kubelet's settings are the key `kubelet` in `kubelet-config` (look for `clusterDNS` and `cgroupDriver`). `kubectl get cm ... -o jsonpath='{.data.ClusterConfiguration}'` prints the document; `yq` on `cp-1` can pick values out of it.
3. Create the ConfigMap with `kubectl create configmap <name> --from-literal=key=value ...` and compare each value with the document you read; the pod network is not the one you may expect.
