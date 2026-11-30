# Must FAIL: the overlay forgets the image transformer: the base tag 2.40 cannot be pulled and the pods never start.
@base mkdir -p /home/ubuntu/kustomize/overlays/canary && printf '%s\n' 'apiVersion: kustomize.config.k8s.io/v1beta1' 'kind: Kustomization' 'namespace: {{ns}}' 'nameSuffix: -canary' 'resources:' '- ../../base' 'labels:' '- pairs:' '    track: canary' '  includeSelectors: true' 'replicas:' '- name: {{app}}' '  count: 2' > /home/ubuntu/kustomize/overlays/canary/kustomization.yaml
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl apply -k /home/ubuntu/kustomize/overlays/canary
kubectl -n {{ns}} rollout status deployment/{{app}}-canary --timeout=40s
