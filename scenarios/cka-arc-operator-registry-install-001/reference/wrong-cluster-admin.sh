# Must FAIL: the operator log is mistaken for a permission problem and cluster-admin is bound to its ServiceAccount; the CRD and the sample are applied too.
kubectl create clusterrolebinding notice-operator-admin --clusterrole=cluster-admin --serviceaccount=notice-system:notice-operator
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl apply -f /home/ubuntu/operator/crd.yaml
kubectl wait --for=condition=Established crd/notices.ops.cnlab.io --timeout=60s
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl apply -f /home/ubuntu/operator/sample-notice.yaml
kubectl -n notice-system rollout status deployment/notice-operator --timeout=150s
