# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm list -n {{ns}} --all; helm history {{rel}} -n {{ns}}; helm get values {{rel}} -n {{ns}}
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm upgrade {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --set replicaCount={{replicas}} --set-string greeting={{greeting}} --wait --timeout 150s
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm history {{rel}} -n {{ns}}
kubectl -n {{ns}} rollout status deployment/{{rel}}-pulse --timeout=150s
