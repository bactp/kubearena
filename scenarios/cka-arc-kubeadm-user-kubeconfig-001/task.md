A colleague, `{{user}}`, needs read access to the cluster for a short review. Prepare a kubeconfig for them on the control-plane node `cp-1` (`ssh cp-1`, you have sudo there):

- file: `/home/ubuntu/{{user}}.conf`, readable by its owner only (mode 0600);
- the user authenticates with a client certificate issued by the cluster CA (embedded in the file, or referenced by file path), with common name `{{user}}` and organization `{{grp}}`;
- the certificate must expire within 12 hours (it is meant for a day of review, not for a year);
- members of the group `{{grp}}` may read (get, list, watch) the objects of all namespaces as the cluster's built-in read-only role allows, and nothing more; in particular they must not see Secrets or change anything.

Do not modify the CA, and do not hand out a copy of the administrator's kubeconfig.
