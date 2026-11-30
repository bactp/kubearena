The Kubernetes API of this cluster is down since the manifest of a control-plane component was edited on `cp-1` (`ssh cp-1`, you have sudo there). `kubectl` only reports connection errors. `crictl` is installed on the node and configured for its container runtime; there is no internet access, only the images that are already on the node can be used.

Find out with `crictl` which component does not run and why, and repair it so that the API answers again. Change only what is wrong: the component stays a static pod with its other settings as they are, and you must not touch its data directory.
