# Must FAIL: the CRD is applied and established, but the sample Notice is never created, so nothing is reconciled.
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl apply -f /home/ubuntu/operator/crd.yaml
kubectl wait --for=condition=Established crd/notices.ops.cnlab.io --timeout=60s
kubectl -n notice-system rollout status deployment/notice-operator --timeout=150s
