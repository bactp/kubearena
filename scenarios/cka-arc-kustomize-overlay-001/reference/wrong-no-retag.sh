# Must FAIL: the overlay forgets the image transformer: busybox:1.36 cannot be pulled and the pods never start.
kubectl apply -k /tmp/kubearena-oracle/{{ns}}/overlays/notag
kubectl -n {{ns}} rollout status deployment/prod-{{app}} --timeout=40s
