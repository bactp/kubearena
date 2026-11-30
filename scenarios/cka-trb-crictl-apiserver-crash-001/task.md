The Kubernetes API of this cluster is down: `kubectl` only reports connection errors. The control plane runs on `cp-1` (`ssh cp-1`, you have sudo there) as static pods, and `crictl` is installed and configured for the node's container runtime.

1. Use the container runtime's view of the node (`crictl`) to look at the **most recent failed attempt** of the API server container, and write two lines into the file `/home/ubuntu/apiserver-crash.txt` on `cp-1`:

       exit_code=<the exit code of that container>
       missing=<the absolute path of the file that the process could not open>

2. Repair the cause so that the API server serves again. Change only what is wrong: the component stays a static pod with its other settings as they are, and its files and certificates are not to be copied around to make a wrong path work.
