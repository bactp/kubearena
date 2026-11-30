# Must FAIL: the upgrade repairs the release and the image, but the greeting stays at the chart default.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm upgrade {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --set replicaCount={{replicas}} --wait --timeout 150s
