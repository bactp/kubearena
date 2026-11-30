Your workstation `base` has `podman` and `buildah`. A container registry runs on `base` at `base:5000` (plain HTTP; the cluster nodes can pull from it). There is no internet access: only the images already in local storage are available, among them `docker.io/library/busybox:1.36.1`.

The directory `~/{{app}}` on `base` holds `serve.sh`, the start script of the `{{app}}` web page, and a draft `Containerfile` that a colleague never got to work (it has several defects; the build and a test run show them). `serve.sh` is final: do not edit it.

1. Fix the `Containerfile` so that the image
   - is based on busybox 1.36.1,
   - contains `serve.sh` as an executable that starts by default when a container runs,
   - has the environment variable `APP_VERSION={{version}}` and runs as user ID `{{uid}}` by default (both set in the image itself, not in Kubernetes).
2. Build it, tag it `base:5000/{{app}}:{{tag}}` and push it to the registry.

The Deployment `{{app}}` and the Service `{{app}}` already exist in namespace `{{ns}}`. The Deployment runs 2 replicas of `base:5000/{{app}}:{{tag}}`; its pods cannot start until the image is in the registry (a pod in back-off retries slowly, `kubectl rollout restart` makes it try again at once). Do not change the Deployment's image, user or environment. When you are done, `http://{{app}}.{{ns}}.svc.cluster.local/` answers `{{app}} {{version}} uid={{uid}}`.
