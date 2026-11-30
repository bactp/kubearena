# Hints
1. Start with `kubectl get pods`: one application has pods that are not Running. Use `describe` on one of them.
2. The events say why the scheduler cannot place the pods. Compare what the pod asks for with the labels of the nodes (`kubectl get nodes --show-labels`).
3. Nodes must not be changed, so remove the impossible nodeSelector from the Deployment's pod template.
