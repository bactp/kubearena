# Indexed Job with fixed completions

## Approach
Generate a skeleton with `kubectl create job {{job}} --image=busybox:1.36.1 --dry-run=client -o yaml -- sh -c '...'`, then add `completions: 6`, `parallelism: 2`, `backoffLimit: 1`, `activeDeadlineSeconds: 120`, `completionMode: Indexed` and `restartPolicy: Never`. Apply and wait for `Complete`.

## What the verifier checks
The five spec fields, the Complete condition, `status.succeeded == 6`, six `shard=N` log lines, and no `ttlSecondsAfterFinished`.

## Why shortcuts fail
The imperative create yields one completion; `parallelism: 6` breaks the concurrency bound; a TTL of 0 removes the finished Job.
