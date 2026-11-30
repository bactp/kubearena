# Extra names on the API server certificate

## Approach
The serving certificate lives in `/etc/kubernetes/pki/apiserver.{crt,key}` and is signed by the cluster CA. `openssl x509 -text` shows its Subject Alternative Names. To add names without touching the CA, remove the old pair and run `kubeadm init phase certs apiserver --apiserver-cert-extra-sans name,ip` (kubeadm adds its default names, the service IP and the node address by itself). The API server watches its serving certificate files and starts presenting the new one within a few seconds, without a restart.

## What the verifier checks
On `cp-1`: the certificate that the API server actually presents on port 6443 (read with `openssl s_client`, after the reload) and the file on disk list the new DNS name and IP address; the original names are still there; the certificate verifies against the CA and matches its key; readyz answers through `admin.conf`. Guards: `ca.crt`, `ca.key`, `admin.conf` and the apiserver manifest are byte-identical to the start.

## Why shortcuts fail
Running kubeadm without removing the old pair changes nothing (kubeadm keeps valid certificates). A self-signed certificate does not verify against the cluster CA. Passing only one of the two names leaves the other one missing.
