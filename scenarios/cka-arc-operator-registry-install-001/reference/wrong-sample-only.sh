# Must FAIL: the operator is restarted, but the CRD is never applied; the sample Notice cannot be created (no matches for kind "Notice").
kubectl -n notice-system rollout restart deployment/notice-operator
kubectl -n notice-system rollout status deployment/notice-operator --timeout=150s
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl apply -f /home/ubuntu/operator/sample-notice.yaml || true
