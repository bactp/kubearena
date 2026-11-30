# Must FAIL: the objects are created from rendered manifests, so no Helm release exists (no release Secret, no ownership annotations).
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm template {{rel}} /home/ubuntu/charts/pulse -n {{ns}} --set replicaCount={{replicas}} --set service.port={{port}} --set-string greeting={{greeting}} | kubectl apply -n {{ns}} -f -
kubectl -n {{ns}} rollout status deployment/{{rel}}-pulse --timeout=120s
