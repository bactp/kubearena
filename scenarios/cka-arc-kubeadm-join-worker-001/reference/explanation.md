# Rejoining a worker with a bootstrap token

## Approach
A kubeadm worker authenticates to the API server for the first time with a bootstrap token, checks the control plane against the hash of the CA public key, and then obtains its own client certificate through the CSR API. With every token deleted, the first step is `kubeadm token create --print-join-command` on `cp-1` (the default lifetime is 24 hours). Running the printed command with sudo on `w-1` makes it a worker again; the pinned pod is then scheduled there.

## What the verifier checks
Node `w-1` is Ready (asked on `cp-1`), kubelet is active and enabled on `w-1`, the kubelet client certificate has the subject `system:node:w-1`, and the Deployment's pod runs on `w-1`. Guards: `kubeadm token list` shows no token without expiry, and the CA, `admin.conf` and the apiserver manifest on `cp-1` are unchanged.

## Why shortcuts fail
Creating a token without joining does not bring the node back. A token with `--ttl 0` joins the node but leaves a credential that never expires behind.
