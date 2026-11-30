# Must FAIL: the base is applied directly into the namespace: wrong names, one replica, a tag that cannot be pulled, no overlay.
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl apply -n {{ns}} -k /home/ubuntu/kustomize/base
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=40s
