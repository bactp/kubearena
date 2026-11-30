The cluster's ingress controller is Traefik (namespace `traefik`). It serves HTTP on node port **30080** and HTTPS on node port **30443** of every node.

The Ingress `{{app}}` in namespace `{{ns}}` publishes the site `{{host}}` (Service `{{app}}`). Over plain HTTP it already works (`curl -H 'Host: {{host}}' http://cp-1:30080/`), but on HTTPS Traefik presents its default certificate, not the one issued for the site.

Make the site work **over HTTPS** with the certificate that was issued for it: on your workstation, `~/certs/{{host}}.crt` and `~/certs/{{host}}.key` (issued by the lab CA in `~/certs/ca.crt`). For example, this must succeed:

    curl --cacert ~/certs/ca.crt --resolve {{host}}:30443:$(getent hosts cp-1 | awk '{print $1}') https://{{host}}:30443/docs/intro

Fix the existing Ingress (do not delete it). Do not modify the Service, the Deployment or the Traefik installation.
