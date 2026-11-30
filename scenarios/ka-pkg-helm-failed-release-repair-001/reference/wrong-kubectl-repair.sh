# Must FAIL: the pods are repaired with kubectl, but the release stays failed.
kubectl -n {{ns}} set image deployment/{{rel}}-pulse web=registry.k8s.io/e2e-test-images/agnhost:2.53
kubectl -n {{ns}} scale deployment/{{rel}}-pulse --replicas={{replicas}}
kubectl -n {{ns}} set env deployment/{{rel}}-pulse GREETING={{greeting}}
kubectl -n {{ns}} rollout status deployment/{{rel}}-pulse --timeout=100s
