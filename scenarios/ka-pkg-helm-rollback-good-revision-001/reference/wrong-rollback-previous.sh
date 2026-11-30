# Must FAIL: `helm rollback` without a revision goes to revision 3, which is the broken image: the rollout stays stuck.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm rollback {{rel}} -n {{ns}}
kubectl -n {{ns}} rollout status deployment/{{rel}}-pulse --timeout=60s
