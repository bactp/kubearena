# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
@base export KUBECONFIG=/home/ubuntu/.kube/config; cd /home/ubuntu/charts && helm show values pulse | head -30
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --set replicaCount={{replicas}} --set service.port={{port}} --set-string greeting={{greeting}} --wait --timeout 150s
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm list -n {{ns}}
kubectl -n {{ns}} rollout status deployment/{{rel}}-pulse --timeout=150s
