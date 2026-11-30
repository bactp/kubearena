# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm history {{rel}} -n {{ns}}
@base export KUBECONFIG=/home/ubuntu/.kube/config; for r in 1 2 3 4; do echo "revision $r"; helm get values {{rel}} -n {{ns}} --revision $r; done
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm rollback {{rel}} 2 -n {{ns}} --wait --timeout 150s
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm history {{rel}} -n {{ns}}
kubectl -n {{ns}} rollout status deployment/{{rel}}-pulse --timeout=150s
