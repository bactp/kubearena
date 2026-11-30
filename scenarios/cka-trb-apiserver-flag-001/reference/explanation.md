# API server that cannot reach etcd

## Approach
Without an API server `kubectl` is useless, so the diagnosis moves to the node. The control-plane components are static pods: the kubelet starts them from `/etc/kubernetes/manifests`. the kubelet journal shows the kube-apiserver container restarting and its log under `/var/log/pods/kube-system_kube-apiserver-*` has its last words: it cannot connect to the etcd endpoint it was given. etcd itself listens on `https://127.0.0.1:2379`; the manifest names another port. Correcting `--etcd-servers` in `kube-apiserver.yaml` is enough: the kubelet watches the directory and recreates the pod, no restart of anything else is needed.

## What the verifier checks
The manifest has the right `--etcd-servers`, and `kubectl get --raw /readyz` (run on `cp-1` with `admin.conf`, because from outside a dead API cannot be told apart from an unreachable one) answers `ok`. Guards: etcd's manifest is byte-identical to the start, the apiserver manifest is still a Pod with its other flags, and the marker ConfigMap still holds its data.

## Why shortcuts fail
Making etcd also listen on the wrong port brings the API back but leaves the faulty flag and changes the etcd manifest. Moving the manifest away removes the control plane.
