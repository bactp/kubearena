# Dangling kubelet client certificate link

## Approach
The kubelet authenticates with the client certificate named in `/etc/kubernetes/kubelet.conf`: `/var/lib/kubelet/pki/kubelet-client-current.pem`. With client certificate rotation, that name is a symlink to a dated file holding certificate and key. The clean-up repointed it at `kubelet-client-{{stamp}}.pem`, which does not exist. At start the kubelet finds its kubeconfig unusable, falls back to the bootstrap kubeconfig, which kubeadm deletes after the join, and exits with `unable to load bootstrap kubeconfig`. That message is a consequence. The lines before it, and `ls -l` in the pki directory, show the broken link. Pointing the link back to the dated certificate that is still there (subject `system:node:w-1`, valid) and restarting the kubelet brings the node back with its own identity.

## What the verifier checks
On `w-1`: the current client certificate parses, is unexpired, belongs to `system:node:w-1` and contains a private key; the kubelet is active and enabled. In the API: node Ready and the pinned pod running on `w-1`. Guards: same Node object, not cordoned; the kubeconfig, the kubelet configuration and the cluster CA unchanged.

## Why shortcuts fail
A restart alone keeps failing. The serving certificate `kubelet.crt` has no key and is not a client identity for `system:node:w-1`. Deleting the pki directory leaves the kubelet with no credentials at all and no bootstrap token to obtain new ones.
