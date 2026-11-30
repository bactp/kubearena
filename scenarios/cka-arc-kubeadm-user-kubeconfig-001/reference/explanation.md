# A short-lived, read-only kubeconfig minted with kubeadm

## Approach
On `cp-1`, `kubeadm kubeconfig user --client-name NAME --org GROUP --validity-period 8h` signs a client certificate with the cluster CA and prints a ready kubeconfig. Saved to the requested path with mode 0600 it authenticates as user NAME in group GROUP, which has no rights yet. A ClusterRoleBinding of the built-in `view` role to the group grants read access to the objects of all namespaces (without Secrets).

## What the verifier checks
On `cp-1`: the file exists with mode 0600; the certificate embedded in it has the requested CN and O, is still valid and expires within 12 hours (`openssl x509 -checkend`); `kubectl auth can-i` run with that kubeconfig says yes to listing pods in all namespaces. Guards: it says no to reading Secrets, deleting pods and creating deployments; `admin.conf` and the CA key are unchanged.

## Why shortcuts fail
Copying `admin.conf` has the wrong identity, a year-long certificate and full rights. A default-validity certificate misses the 12-hour limit. Without a binding the credential reads nothing; binding `cluster-admin` allows far more than asked.
