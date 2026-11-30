# Hints
1. Kubernetes has no user objects: an identity is the subject of a client certificate (common name = user, organization = group) signed by the cluster CA. kubeadm can mint such a kubeconfig on the control-plane node: `kubeadm kubeconfig user --help`.
2. The same command has a flag for the certificate lifetime and prints the kubeconfig to standard output: redirect it to the file and set the mode with `chmod`. Check the result with `kubectl --kubeconfig <file> auth can-i list pods -A` and with `openssl x509 -noout -subject -enddate` on the decoded certificate.
3. The certificate alone grants nothing. Bind the built-in `view` ClusterRole to the group (not to the user) with a ClusterRoleBinding; `view` already excludes Secrets and every write.
