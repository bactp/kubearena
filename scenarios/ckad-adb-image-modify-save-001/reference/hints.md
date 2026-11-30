# Hints
1. `podman pull base:5000/{{app}}:{{oldtag}}` and `podman image inspect` show the image's `Config` (user, environment, command). A new image can start `FROM` that image; `podman build`, `buildah from` + `buildah config` + `buildah commit`, or `podman commit --change` all work.
2. Only `ENV MODE={{mode}}` and `USER {{uid}}` need to change; the command stays. Tag the result `base:5000/{{app}}:{{newtag}}` and push only that tag; never push `{{oldtag}}` again. `curl http://base:5000/v2/{{app}}/tags/list` lists the tags.
3. `podman save -o /home/ubuntu/export/{{app}}-{{newtag}}.tar base:5000/{{app}}:{{newtag}}` writes a docker-archive. Then `kubectl -n {{ns}} set image deployment/{{app}} web=base:5000/{{app}}:{{newtag}}` and wait for the rollout.
