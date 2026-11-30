# Must FAIL: uninstalling and reinstalling loses the history of the release (revision 1 is a different object) and the settings given at the first install.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm uninstall {{rel}} -n {{ns}}
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --set replicaCount={{replicas}} --wait --timeout 150s
