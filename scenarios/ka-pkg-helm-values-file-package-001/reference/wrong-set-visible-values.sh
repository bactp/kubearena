# Must FAIL: the values are typed on the command line from memory and the nested resources block of the file is missed.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse-0.3.0.tgz -n {{ns}} --set replicaCount={{replicas}} --set service.port={{port}} --set-string greeting={{greeting}} --set-string region={{region}} --wait --timeout 150s
