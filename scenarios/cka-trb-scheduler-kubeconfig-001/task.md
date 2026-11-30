Pods in namespace `{{ns}}` do not start: the Deployment `{{app}}` there has two replicas, both stay `Pending`, and `kubectl describe` shows no events about scheduling at all. Other parts of the cluster still answer normally.

Find out why and repair it so that the two pods run. The control plane is a kubeadm installation; work on the control-plane node `cp-1` (`ssh cp-1`, you have sudo there). Change only what is wrong: do not bypass the scheduler, and keep the component a static pod with its other settings as they are.
