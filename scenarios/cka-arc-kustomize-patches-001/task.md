On your workstation, `~/kustomize-lab/base` holds a Kustomize base: two Deployments (`{{app}}-web` and `{{app}}-worker`) and a Service `{{app}}-web`. Do not change these files and do not apply the base itself.

Create an overlay in `~/kustomize-lab/overlays/staging` that builds on the base and makes the following changes, then deploy it with `kubectl apply -k`:
- Place all objects in namespace `{{ns}}` and add the name suffix `-stg` to every object.
- Add the label `tier=staging` to every object and to the pod templates of the Deployments. The label must **not** be added to any selector (Deployment selectors and the Service selector stay as they are in the base).
- Only in the worker Deployment: set the container's environment variable `MODE=batch`, a memory request of `32Mi` and a memory limit of `64Mi`. The web Deployment must keep its container exactly as in the base.

All pods must run and the Service must have a ready endpoint.
