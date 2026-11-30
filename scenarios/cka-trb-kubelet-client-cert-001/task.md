After a clean-up of old certificate files on worker node `w-1`, the node shows as NotReady in `kubectl get nodes`, and the pod of Deployment `{{app}}` in namespace `{{ns}}`, which has to run on `w-1`, stays Pending.

Find out what stops the kubelet on `w-1` (reach it with `ssh w-1`; you have sudo there) and repair it, so that the node is Ready again, the pod of `{{app}}` runs there, and the fix survives a restart of the machine.

Do not delete, re-register or cordon the node, and do not change the kubelet's kubeconfig, its configuration file or the cluster CA file.
