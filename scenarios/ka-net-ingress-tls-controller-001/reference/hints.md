# Hints
1. The Ingress already works over HTTP; what is missing for HTTPS? Look at `kubectl -n {{ns}} get ingress {{app}} -o yaml` for a `tls` section.
2. HTTPS for an Ingress needs a `kubernetes.io/tls` Secret in the Ingress's namespace and a `spec.tls` entry that lists the host and the Secret.
3. `kubectl -n {{ns}} create secret tls {{app}}-tls --cert ~/certs/{{host}}.crt --key ~/certs/{{host}}.key`, then add `tls: [{hosts: [{{host}}], secretName: {{app}}-tls}]` to the Ingress spec.
