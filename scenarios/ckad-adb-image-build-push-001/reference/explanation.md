# Build, tag, push

## Approach
The draft fails three ways: `busybox:latest` cannot be pulled without internet (the local `docker.io/library/busybox:1.36.1` must be used), `COPY server.sh` names a file that does not exist, and `serve.sh` is copied with mode 0644, so the container dies with "permission denied". A working Containerfile is `FROM docker.io/library/busybox:1.36.1`, `COPY serve.sh /usr/local/bin/serve.sh`, `RUN chmod 0755 ...` (or `chmod +x` on the host file), `ENV APP_VERSION={{version}}`, `USER {{uid}}`, `CMD ["serve.sh"]`. Build it as `base:5000/{{app}}:{{tag}}` and `podman push` it (the registry is marked insecure in `/etc/containers/registries.conf.d`). The Deployment already exists with that reference and its pods wait in ImagePullBackOff; once the image is in the registry the nodes pull it over HTTP (a `rollout restart` skips the back-off).

## What the verifier checks
In the registry: the tag `{{tag}}` exists, and the image config (read from the manifest and the config blob) has `APP_VERSION={{version}}` and user `{{uid}}`. In the cluster: the existing Deployment still runs exactly `base:5000/{{app}}:{{tag}}` with 2 replicas, the rollout is complete, and the Service answers `{{app}} {{version}} uid={{uid}}`. Guard: `serve.sh` is byte-for-byte unchanged.

## Why shortcuts fail
Setting the variable and `runAsUser` on the Deployment gives the right page from a wrong image. An image that is only built locally is invisible to the nodes (ImagePullBackOff). Pushing `:latest` (and re-pointing the Deployment) misses the tag the task asks for.
