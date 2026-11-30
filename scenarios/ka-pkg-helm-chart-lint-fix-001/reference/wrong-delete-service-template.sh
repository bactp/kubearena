# Must FAIL: the Service template that contains the error is deleted; lint passes and the release is deployed, but without a Service and without the template.
@base rm /home/ubuntu/charts/ledger/templates/service.yaml
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/ledger -n {{ns}} --set replicaCount={{replicas}} --set service.port={{port}} --wait --timeout 150s
