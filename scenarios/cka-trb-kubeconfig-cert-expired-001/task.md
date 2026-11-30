In namespace `{{ns}}` the Deployment `{{app}}` has two replicas and both pods stay `Pending`; `kubectl describe` shows no scheduling events at all. Everything else answers normally. The cluster is a kubeadm installation.

Find the cause on the control-plane node `cp-1` (`ssh cp-1`, you have sudo there) and repair it so that the two pods run. Change only what is wrong: the component keeps being a static pod with its manifest as it is, the other components' credentials are left alone, and no administrator credentials may be copied into any component's configuration.
