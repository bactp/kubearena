# Kubelet that cannot reach the API server

## Approach
The kubelet process is fine (`systemctl status kubelet` is active), so the node goes NotReady only because its heartbeats never arrive. Its journal repeats `dial tcp <cp-1 IP>:{{badport}}: connect: connection refused`. The kubelet takes the API server address from the kubeconfig named by `--kubeconfig` in the kubeadm drop-in, `/etc/kubernetes/kubelet.conf`, whose `server:` line has port {{badport}`; the API server listens on 6443. After correcting the port the kubelet must be restarted, because it reads the kubeconfig only when it starts. The node turns Ready and the pending pod pinned to `w-1` is started.

## What the verifier checks
On `w-1`: the kubeconfig names port 6443, the kubelet is active and enabled; in the API: node Ready, the Deployment's pod running on `w-1`. Guards: same Node object and schedulable, kubeconfig still with the cluster CA and the rotating client certificate and no `insecure-skip-tls-verify`, kubelet configuration file unchanged, Deployment unchanged.

## Why shortcuts fail
Restarting the kubelet alone changes nothing. Fixing the file without a restart leaves the kubelet dialling the old port. Replacing the CA with `insecure-skip-tls-verify` makes the node Ready but removes the check that the kubelet talks to the real API server.
