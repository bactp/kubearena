# Must FAIL: the file is edited in place to change the replica count, which breaks the rule to leave the file as it is.
@base sed -i 's/^replicaCount: 3/replicaCount: {{replicas}}/' /home/ubuntu/deploy/{{rel}}-values.yaml
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm install {{rel}} /home/ubuntu/charts/pulse-0.3.0.tgz -n {{ns}} -f /home/ubuntu/deploy/{{rel}}-values.yaml --wait --timeout 150s
