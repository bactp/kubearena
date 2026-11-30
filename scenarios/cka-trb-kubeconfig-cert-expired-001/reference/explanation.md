# A component whose embedded client certificate has expired

## Approach
`scheduler.conf` carries the scheduler's client certificate inline. When that certificate is past its validity the scheduler cannot authenticate (its log shows an x509 expiry / Unauthorized error), so no pod is ever scheduled and nothing shows up in `kubectl describe`. `kubeadm certs check-expiration` shows `scheduler.conf` as expired. `kubeadm certs renew scheduler.conf` issues a new certificate for the same identity (`system:kube-scheduler`) and the same key, and rewrites the embedded data; the scheduler process only reads the file at start, so its container has to be restarted.

## What the verifier checks
The certificate embedded in the file is valid for at least 300 days, its subject is `system:kube-scheduler`, it verifies against the cluster CA and matches the embedded key; the pods of the Deployment are Running and a scheduler container is running. Guards: the `server` address in the file is kept, the scheduler manifest, the CA, `controller-manager.conf` and `admin.conf` are byte-identical to the start.

## Why shortcuts fail
Renewing a different kubeconfig, copying the administrator's kubeconfig over `scheduler.conf` (wrong identity), or renewing without restarting all leave the check red.
