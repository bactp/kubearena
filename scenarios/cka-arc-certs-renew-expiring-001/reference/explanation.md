# Renew the certificates that are about to expire

## Approach
`kubeadm certs check-expiration` shows that three leaf certificates have about ten days left (the API server's serving certificate, its client certificate for the kubelets and its front-proxy client certificate), while the others have a year. `kubeadm certs renew <name>` re-issues each one from the existing CA with the same names and key usage, and writes the files. The API server reloads its serving certificate from disk when the file changes, so the live endpoint presents the new certificate shortly afterwards (it can be checked with `openssl s_client`; a restart of the static pod is not needed).

## What the verifier checks
The three files on disk and the certificate that the live API server presents are valid for at least 300 more days, still carry the old names (kubernetes, cp-1, 10.96.0.1) and chain to the right CAs, the kubelet client certificate keeps its subject, and `/readyz` answers `ok` through `admin.conf`. Guards: both CAs, the etcd server and peer certificates and the API server manifest are byte-identical to the start, the marker ConfigMap survives.

## Why shortcuts fail
Missing one of the due certificates leaves a short-lived file; a hand-made self-signed certificate does not chain to the CA; `renew all` touches certificates that were not due.
