# Must FAIL: the Service is deleted and exposed again; it works, but it has a new ClusterIP and UID that clients do not know.
kubectl -n {{ns}} delete service {{app}}
kubectl -n {{ns}} expose deployment {{app}} --name={{app}} --port=80 --target-port=8080
