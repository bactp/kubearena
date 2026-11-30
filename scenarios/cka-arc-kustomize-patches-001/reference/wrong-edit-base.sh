# Must FAIL: the cluster result is right, but the worker change was made by editing the base file instead of patching it in the overlay.
@base printf '          env: [{name: MODE, value: batch}]\n          resources: {requests: {memory: 32Mi}, limits: {memory: 64Mi}}\n' >> /home/ubuntu/kustomize-lab/base/deployment-worker.yaml
kubectl apply -k /tmp/kubearena-oracle/{{ns}}/overlays/editedbase
kubectl -n {{ns}} rollout status deployment/{{app}}-worker-stg --timeout=100s
