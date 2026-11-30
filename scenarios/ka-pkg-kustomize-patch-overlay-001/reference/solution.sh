# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl kustomize /home/ubuntu/kustomize/base | head -60
@base mkdir -p /home/ubuntu/kustomize/overlays/canary && printf '%s\n' 'apiVersion: kustomize.config.k8s.io/v1beta1' 'kind: Kustomization' 'namespace: {{ns}}' 'nameSuffix: -canary' 'resources:' '- ../../base' 'labels:' '- pairs:' '    track: canary' '  includeSelectors: true' 'images:' '- name: registry.k8s.io/e2e-test-images/agnhost' '  newTag: "2.53"' 'replicas:' '- name: {{app}}' '  count: 2' > /home/ubuntu/kustomize/overlays/canary/kustomization.yaml
@base export KUBECONFIG=/home/ubuntu/.kube/config; kubectl kustomize /home/ubuntu/kustomize/overlays/canary | head -80; kubectl apply -k /home/ubuntu/kustomize/overlays/canary
kubectl -n {{ns}} rollout status deployment/{{app}}-canary --timeout=150s
