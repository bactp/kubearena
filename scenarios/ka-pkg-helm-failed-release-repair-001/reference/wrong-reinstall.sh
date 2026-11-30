# Must FAIL: uninstall and install give a healthy release, but the record of the failed install (revision-1 Secret) is replaced.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm uninstall {{rel}} -n {{ns}}
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --set replicaCount={{replicas}} --set-string greeting={{greeting}} --wait --timeout 150s
