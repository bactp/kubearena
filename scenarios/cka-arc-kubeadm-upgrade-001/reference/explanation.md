# kubeadm upgrade 1.35 to 1.36 from an offline mirror

## Approach
Add the mirror as an apt source (`deb [trusted=yes] file:/opt/k8s-mirror/v1.36 ./`) and refresh the package lists. Release the hold on `kubeadm`, install `kubeadm=1.36.5-1.1`, and run `kubeadm upgrade plan` then `kubeadm upgrade apply v1.36.5`: kubeadm checks the cluster, upgrades etcd, the API server, controller manager and scheduler static pods (the images are preloaded), CoreDNS and kube-proxy, renews certificates and records the version in the `kubeadm-config` ConfigMap. Then drain `cp-1`, release the holds on `kubelet` and `kubectl`, install `1.36.5-1.1`, `systemctl daemon-reload && systemctl restart kubelet`, uncordon the node and hold all three packages again.

## What the verifier checks
On `cp-1`: the API server reports `v1.36.5`, the `ClusterConfiguration` says `kubernetesVersion: v1.36.5`, the three static-pod manifests use `v1.36.5` images, the installed packages are `1.36.5-1.1`, the node reports kubelet `v1.36.5`, and `apt-mark showhold` lists the three packages. Guards: the node is Ready and schedulable, kubelet is active, ConfigMap `{{cm}}` still has `token={{token}}`, and the Deployment `{{app}}` and CoreDNS have all replicas ready.

## Why shortcuts fail
Upgrading kubeadm and the control plane but not the kubelet leaves the node at v1.35.9 (and kubectl too). Installing all three packages without `kubeadm upgrade apply` leaves the control plane at v1.35.9. A complete upgrade that leaves the packages unheld fails the hold check: the next `apt upgrade` would move them without a control-plane upgrade.
