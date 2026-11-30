The security team wants every kubeadm-managed certificate of this cluster that expires within the next {{days}} days renewed. On the control-plane node `cp-1` (`ssh cp-1`, you have sudo there):

- find out which certificates are affected (the cluster is a kubeadm installation);
- renew exactly those with kubeadm, using the existing CA. Certificates that are not due must stay as they are, and so must the CAs and the manifest of the API server;
- make sure the **running** API server presents the renewed serving certificate, not only the file on disk, and that the API is ready afterwards.

The API server's names, the CA and the node's `admin.conf` must keep working; do not generate certificates by hand with openssl.
