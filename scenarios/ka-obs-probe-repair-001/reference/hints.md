# Hints
1. `kubectl describe pod` lists the probe failure and the status code it got.
2. Compare the readiness probe's path and port with what the application actually serves.
3. Patch the container: readiness `httpGet /healthz` on port {{port}}. Do not remove the probes.
