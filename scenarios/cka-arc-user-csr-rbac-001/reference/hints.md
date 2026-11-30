# Hints
1. `openssl genrsa -out FILE 2048` makes the key; `openssl req -new -key FILE -subj "/CN=..." -out FILE.csr` makes the request.
2. A CertificateSigningRequest needs `spec.request` set to the base64 of the PEM request, on one line (`base64 -w0`). `kubectl explain csr.spec` lists the fields; there is no `kubectl create csr`.
3. The signer for API client certificates is `kubernetes.io/kube-apiserver-client`. Approval is `kubectl certificate approve NAME`.
4. `kubectl create role` and `kubectl create rolebinding --user=NAME` are enough for the permissions; verify with `kubectl auth can-i --as=NAME ...`.
