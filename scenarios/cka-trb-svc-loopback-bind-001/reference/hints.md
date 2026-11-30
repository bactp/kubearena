# Hints
1. Check the chain from the Service to the pods: `kubectl get endpointslices -l kubernetes.io/service-name={{app}}` lists the pod IPs and the port. Are they the right pods and the right port?
2. Try the pod IP itself from another pod (`kubectl run tmp --rm -it --image=busybox:1.36.1 --restart=Never -- wget -qO- http://<pod-ip>:{{port}}/`). If even that is refused, the problem is inside the pod, not in the Service. Note that `kubectl port-forward` connects to the pod's loopback interface and therefore proves nothing here.
3. Look at what address the server binds to: the container's log line and its environment (`kubectl set env deployment/{{app}} --list`). A server that listens on `127.0.0.1` only accepts connections from inside its own pod.
