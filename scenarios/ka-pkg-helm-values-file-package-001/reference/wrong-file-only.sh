# Must FAIL: the file is used but the one value that must differ is forgotten: three replicas.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse-0.3.0.tgz -n {{ns}} -f /home/ubuntu/deploy/{{rel}}-values.yaml --wait --timeout 150s
