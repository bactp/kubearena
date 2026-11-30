# Must FAIL: the upgrade is a new revision with the right replica count, but it resets the Service port, greeting and region to the chart defaults.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm upgrade {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --set replicaCount={{replicas}} --wait --timeout 150s
