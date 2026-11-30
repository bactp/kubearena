# Must FAIL: fixing the image with kubectl makes pods start, but the release stays at revision 4 and keeps the greeting of revision 4; Helm does not know about the repair.
kubectl -n {{ns}} set image deployment/{{rel}}-pulse web=registry.k8s.io/e2e-test-images/agnhost:2.53
kubectl -n {{ns}} rollout status deployment/{{rel}}-pulse --timeout=100s
