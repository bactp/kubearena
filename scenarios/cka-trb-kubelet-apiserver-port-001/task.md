Worker node `w-1` shows as NotReady in `kubectl get nodes`, and the pod of Deployment `{{app}}` in namespace `{{ns}}`, which has to run on `w-1`, stays Pending. The team on call already checked that the kubelet service on `w-1` is running.

Find out what stops the node from reporting, working on the machine (`ssh w-1`, you have sudo there), and repair it so that `w-1` is Ready again, the pod of `{{app}}` runs there, and the fix survives a restart of the machine.

Do not delete, re-register or cordon the node. The kubelet must keep its own credentials and keep verifying the API server's certificate; change only what is wrong.
