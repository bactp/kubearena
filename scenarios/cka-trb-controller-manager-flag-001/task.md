In namespace `{{ns}}` the Deployment `{{app}}` (two replicas) never gets any pods: `kubectl get deployment` shows `0/2`, a ReplicaSet exists, but it never creates a pod and shows no errors. The other control-plane components look alive.

Find the cause and repair it so that the two pods run. Work on the control-plane node `cp-1` (`ssh cp-1`, you have sudo there). Change only what is wrong: the component stays a static pod with its other settings as they are, and the pods must be created by the Deployment (do not create pods by hand).
