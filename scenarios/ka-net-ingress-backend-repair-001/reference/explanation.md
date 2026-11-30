# Ingress that points at nothing

## Root cause
1. `backend.service.name` is `{{app}}-svc`; the Service is called `{{app}}`.
2. The backend references port number 80, but the Service port is 8080 and is named `http`. Naming the port is the stable form: it keeps working if the number changes.
3. `ingressClassName` is `{{class}}-legacy`, which does not exist; `kubectl get ingressclass` lists `{{class}}`.

## Approach
Read the Service and the IngressClasses, then patch the Ingress in place: `ingressClassName: {{class}}` and `backend.service: {name: {{app}}, port: {name: http}}`. No controller runs here, so the object is judged by its fields, which `kubectl describe ingress` also summarises.

## What the verifier checks
Backend Service name, port by name (and no port number), IngressClass name and existence; Ingress UID, host, path and pathType unchanged; Service and Deployment unchanged.

## Why shortcuts fail
Fixing only one of the three references leaves the others broken. Using the port number fails the by-name requirement. Re-creating the Ingress gives it a new UID.
