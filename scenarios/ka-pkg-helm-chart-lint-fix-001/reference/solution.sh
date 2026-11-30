# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm lint /home/ubuntu/charts/ledger || true
@base sed -i 's/servcie/service/' /home/ubuntu/charts/ledger/templates/service.yaml
@base helm lint /home/ubuntu/charts/ledger
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm template {{rel}} /home/ubuntu/charts/ledger --set service.port={{port}} > /dev/null
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/ledger -n {{ns}} --set replicaCount={{replicas}} --set service.port={{port}} --wait --timeout 150s
kubectl -n {{ns}} rollout status deployment/{{rel}}-ledger --timeout=150s
