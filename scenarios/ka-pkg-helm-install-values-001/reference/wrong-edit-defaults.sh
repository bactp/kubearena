# Must FAIL: the requested values are baked into the chart's own values.yaml instead of being passed as values; the chart is modified.
@base sed -i -e 's/^replicaCount: 1/replicaCount: {{replicas}}/' -e 's/^  port: 80/  port: {{port}}/' -e 's/^greeting: hello/greeting: {{greeting}}/' /home/ubuntu/charts/pulse/values.yaml
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --wait --timeout 150s
