# Hints
1. `helm lint DIR` prints the error with the template file it comes from; `helm template RELEASE DIR` renders the manifests locally and shows the rendering error in detail.
2. The error is a Go-template error: a value path that does not exist. Compare the names used in the template with `values.yaml`.
3. After the fix `helm lint` must say `0 chart(s) failed`. Then `helm install RELEASE DIR -n NS --set replicaCount=N --set service.port=P`.
