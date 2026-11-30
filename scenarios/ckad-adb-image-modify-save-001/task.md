The `{{app}}` service in namespace `{{ns}}` runs the image `base:5000/{{app}}:{{oldtag}}` from the registry on your workstation `base` (`base:5000`, plain HTTP; `podman` and `buildah` are installed on `base`, there is no internet). The image runs as root. Its source is lost: start from the image in the registry. Other teams still deploy `{{oldtag}}`, so that tag must keep pointing to exactly the image it points to now.

1. Create a new image `base:5000/{{app}}:{{newtag}}` from `base:5000/{{app}}:{{oldtag}}` that, by default, runs as user ID `{{uid}}` and has the environment variable `MODE={{mode}}`; everything else stays as in the original image. Push it to the registry.
2. Export the new image with `podman save` in the docker-archive format (podman's default) to `/home/ubuntu/export/{{app}}-{{newtag}}.tar` on `base`.
3. Switch the Deployment `{{app}}` to the new image. Do not set the user or the environment in the Deployment: they must come from the image.

When you are done, `http://{{app}}.{{ns}}.svc.cluster.local/` answers `{{app}} mode={{mode}} uid={{uid}}`.
