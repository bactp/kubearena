# Hints
1. A ReplicaSet that exists but creates nothing, with no errors anywhere, means the controller that should fill it is not doing its job. Which control-plane component runs the ReplicaSet and Deployment controllers, and how is it started? On `cp-1` look at its static pod manifest.
2. Read `/etc/kubernetes/manifests/kube-controller-manager.yaml` and compare its command line with what kubeadm normally writes: is there a flag that restricts which controllers are started? `kube-controller-manager --help` explains the syntax of that list.
3. Remove the `--controllers=...` line (or make it enable every controller again). The kubelet recreates the static pod by itself; after about a minute the ReplicaSet creates the pods.
