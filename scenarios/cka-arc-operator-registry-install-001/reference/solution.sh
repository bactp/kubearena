# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
kubectl -n notice-system logs deploy/notice-operator --tail=5
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl apply -f /home/ubuntu/operator/crd.yaml
kubectl wait --for=condition=Established crd/notices.ops.cnlab.io --timeout=60s
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl apply -f /home/ubuntu/operator/sample-notice.yaml
kubectl -n notice-system rollout status deployment/notice-operator --timeout=150s
