# Must FAIL: revision 1 is healthy, but it is not the latest healthy one: it carries the older greeting.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm rollback {{rel}} 1 -n {{ns}} --wait --timeout 150s
