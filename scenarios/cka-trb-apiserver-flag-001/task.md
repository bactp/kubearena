The cluster's API server on the control-plane node `cp-1` is down: `kubectl` answers with "connection refused", both on `base` and on `cp-1` itself.

Bring the API server back. Work on the node (`ssh cp-1`, you have sudo there); the container runtime and the kubelet still run, and the logs of the control-plane containers are on that machine. Change only what is wrong: the API server must stay a static pod with its other settings as they are, and etcd must not be touched.

The ConfigMap `{{app}}-notes` in namespace `{{ns}}` holds data that has to survive.
