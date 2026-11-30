# Modify an image without its source, keep the old tag, export it

## Approach
Pull `base:5000/{{app}}:{{oldtag}}`, build a two-line derivative (`FROM base:5000/{{app}}:{{oldtag}}`, `ENV MODE={{mode}}`, `USER {{uid}}`), tag it `base:5000/{{app}}:{{newtag}}` and push only that tag. The old tag keeps its manifest. `podman save -o /home/ubuntu/export/{{app}}-{{newtag}}.tar base:5000/{{app}}:{{newtag}}` writes a docker-archive (the default format) whose `manifest.json` names the tag. `kubectl set image` on container `web` rolls the Deployment over; the start script reads `MODE` and prints the user ID, so the page shows both.

## What the verifier checks
In the registry: the tag `{{newtag}}` exists and its image config has user `{{uid}}`, `MODE={{mode}}` and the original command. The archive's `manifest.json` lists `base:5000/{{app}}:{{newtag}}` and its config has user `{{uid}}`. In the cluster: the Deployment's image, a complete rollout and the page `{{app}} mode={{mode}} uid={{uid}}`. Guard: the registry's link file of the tag `{{oldtag}}` (the manifest digest it points to) is unchanged and the tag is still listed.

## Why shortcuts fail
Pushing the new image over `{{oldtag}}` too breaks the guard. Skipping `podman save` leaves no archive. Re-tagging the old image and setting `MODE` and `runAsUser` on the Deployment gives the right page from an image that still runs as root.
