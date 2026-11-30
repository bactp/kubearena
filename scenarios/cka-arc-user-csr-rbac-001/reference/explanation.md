# Client certificate through the CSR API plus a namespaced Role

## Approach
`openssl genrsa` and `openssl req -new -subj "/CN={{user}}"` on the workstation; a CSR manifest with `request: <base64 -w0 of the PEM>`, `signerName: kubernetes.io/kube-apiserver-client`, `usages: [client auth]`, `expirationSeconds: 86400`; `kubectl certificate approve`; then `kubectl create role pod-reader --verb=get,list,watch --resource=pods` and a RoleBinding to the user in `{{ns}}`.

## What the verifier checks
The CSR object (signer, usage, lifetime, Approved, issued certificate present) and `kubectl auth can-i --as={{user}}`: get and list pods in `{{ns}}` allowed; delete pods, read secrets, pods in `kube-system` and list nodes denied.

## Why shortcuts fail
A cluster-wide binding opens other namespaces; the legacy signer yields no certificate and the wrong signerName; RBAC alone or a certificate alone leaves one goal unmet.

## Limit
The common name inside the request and the key file on the workstation are not inspected: the platform has no channel to read them.

## Note for maintainers
CertificateSigningRequests are cluster-scoped and not covered by the API-level reset, so `setup/setup.sh` deletes any stale `{{user}}-access` request before each trial.
