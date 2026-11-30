# Init container hand-over through an emptyDir

## Approach
Skeleton from `kubectl run --dry-run=client -o yaml`, then add `initContainers: [prep]`, a `volumes` entry `work` (`emptyDir: {}`) and a `volumeMounts` entry at `/work` in both containers. Apply and wait for Ready.

## What the verifier checks
The init container is named `prep` and mounts `/work`; the volume is an emptyDir; the init container terminated with exit code 0; the Pod is Ready; container `app` logged `token={{token}}`.

## Why shortcuts fail
Without an init container the structure check fails; an init container with a private filesystem leaves `app` without a file; a hostPath volume is not an emptyDir.
