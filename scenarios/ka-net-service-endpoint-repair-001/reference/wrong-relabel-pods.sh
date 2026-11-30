# Must FAIL: traffic works again, but the Deployment's pod template was changed to match the Service (template guard).
kubectl -n {{ns}} patch deployment {{app}} --type merge -p '{"spec":{"template":{"metadata":{"labels":{"tier":"frontend"}}}}}'
