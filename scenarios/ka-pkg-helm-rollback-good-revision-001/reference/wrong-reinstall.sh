# Must FAIL: uninstalling and installing again destroys the revision history and cannot restore revision 2's greeting.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm uninstall {{rel}} -n {{ns}}
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --set replicaCount=2 --set service.port={{port}} --wait --timeout 150s
