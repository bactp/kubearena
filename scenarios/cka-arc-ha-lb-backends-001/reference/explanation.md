# Repairing the load balancer of an HA control plane

## Approach
In a highly available kubeadm cluster all clients, including the kubelets and the kubeconfigs, talk to one endpoint (`controlPlaneEndpoint`) that load-balances the API servers. Here that is haproxy on `base`. With `cp-2` in maintenance the cluster should serve through `cp-1` and `cp-3`, but the `cp-3` backend is listed at an address nobody has, so its health check fails and `cp-1` carries everything. The repair is in `/etc/haproxy/haproxy.cfg`: list `cp-1`, `cp-2` and `cp-3` at their real addresses on port 6443, validate with `haproxy -c`, and restart haproxy. Its TCP health check takes `cp-2` out while it is down and back in when it returns.

## What the verifier checks
Six consecutive requests to `https://k8s-api:6443/readyz` from `base` succeed; the backend lists all three control planes at the addresses in `/etc/hosts` on port 6443; haproxy is active and enabled; the report names `cp-1` and `cp-3`. Guards: `cp-2`'s manifest stays in `/root/maintenance` unchanged, the kubeconfig on `base` still uses `k8s-api:6443`, and the API server manifests on `cp-1` and `cp-3` are unchanged.

## Why shortcuts fail
Ending the maintenance brings the API back through `cp-2` but breaks the maintenance constraint and leaves the load balancer wrong. Deleting the faulty `cp-3` line keeps the endpoint answering but leaves a control plane that can never be used. Pointing the kubeconfig at one API server bypasses the load balancer and removes the high availability.
