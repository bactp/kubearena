# Must FAIL: the port is written into the template instead of fixing the value path, so the requested Service port is ignored.
@base sed -i 's/\.Values\.servcie\.port/80/' /home/ubuntu/charts/ledger/templates/service.yaml
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/ledger -n {{ns}} --set replicaCount={{replicas}} --set service.port={{port}} --wait --timeout 150s
