A new colleague, user `{{user}}`, needs read-only access to Pods in namespace `{{ns}}`. Authentication will be done with a client certificate issued by the cluster CA.

On your workstation:
1. Generate a 2048-bit RSA private key and a certificate request whose subject common name is `{{user}}` (use `openssl`). Keep the key in your home directory with mode 0600.
2. Submit the request to the cluster as a CertificateSigningRequest named `{{user}}-access` for the signer that issues client certificates for the API server, usage `client auth`, valid for 86400 seconds.
3. Approve the request as the cluster administrator and make sure the certificate was issued.
4. Allow `{{user}}` to `get`, `list` and `watch` Pods in `{{ns}}` only. Nothing else, nowhere else.
