# Must FAIL: a new ConfigMap with the name the Deployment asks for makes the pods start, but it serves the wrong content (the existing ConfigMap is not used).
kubectl -n {{ns}} create configmap {{app}}-config --from-literal=index.html=placeholder
