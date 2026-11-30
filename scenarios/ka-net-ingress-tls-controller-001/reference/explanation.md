# An Ingress that works over HTTP, made to serve HTTPS

## Root cause
The Ingress has class `traefik` and pathType `Prefix`, so Traefik already serves `{{host}}` over HTTP. It has no `spec.tls`: on 30443 Traefik presents its default self-signed certificate, which clients that trust the lab CA reject.

## Fix
```
kubectl -n {{ns}} create secret tls {{app}}-tls --cert ~/certs/{{host}}.crt --key ~/certs/{{host}}.key
kubectl -n {{ns}} patch ingress {{app}} --type json -p '[{"op":"add","path":"/spec/tls","value":[{"hosts":["{{host}}"],"secretName":"{{app}}-tls"}]}]'
```

## What the verifier checks
From `base`, `curl --cacert ~/certs/ca.crt` to `https://{{host}}:30443/` and `/docs/intro` (resolved to cp-1) verifies the certificate chain and reaches the application pods. The Ingress keeps its UID, host and backend; the Service, the Deployment, the Traefik Deployment and the IngressClass are unchanged.

## Why shortcuts fail
Without `spec.tls` the default certificate fails verification. A Secret in another namespace (e.g. `traefik`) cannot be referenced by the Ingress, so the default certificate is used. A `secretName` that does not match the Secret has the same effect.
