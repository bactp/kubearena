Worker node `w-1` is NotReady and says that its network plugin is not ready. The Deployment `{{app}}` in namespace `{{ns}}` is pinned to `w-1`, and its pods do not start.

Find out on the node (`ssh w-1`, you have sudo there) what the container runtime is missing, and restore it in the way the cluster's network plugin is meant to install it, so that the node reports Ready and the pods of `{{app}}` run. Do not delete the node, and do not edit the Deployment or the network plugin's DaemonSet.
