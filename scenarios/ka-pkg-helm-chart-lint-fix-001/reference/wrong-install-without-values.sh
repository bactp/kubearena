# Must FAIL: the chart is repaired and installed, but the requested replica count and Service port are not passed, so the chart defaults (1 replica, port 80) are deployed.
@base sed -i 's/servcie/service/' /home/ubuntu/charts/ledger/templates/service.yaml
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/ledger -n {{ns}} --wait --timeout 150s
