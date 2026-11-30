Worker node `w-1` is NotReady and describes its container runtime as unavailable.

Find the cause on the machine itself (`ssh w-1`, you have sudo there) and repair the container runtime so that the node reports Ready again, using the runtime's own log to tell you what is wrong. Keep the runtime on the cgroup driver the kubelet uses (systemd), do not touch the kubelet, and do not delete the node.
