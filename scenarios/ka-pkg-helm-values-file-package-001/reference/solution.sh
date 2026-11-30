# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
@base ls -l /home/ubuntu/charts /home/ubuntu/deploy; cat /home/ubuntu/deploy/{{rel}}-values.yaml
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse-0.3.0.tgz -n {{ns}} -f /home/ubuntu/deploy/{{rel}}-values.yaml --set replicaCount={{replicas}} --wait --timeout 150s
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm get values {{rel}} -n {{ns}}
kubectl -n {{ns}} rollout status deployment/{{rel}}-pulse --timeout=150s
