# Must FAIL: a release is installed but none of the requested values is applied.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --wait --timeout 150s
