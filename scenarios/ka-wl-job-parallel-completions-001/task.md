In namespace `{{ns}}`, run a Job named `{{job}}` that works through 6 shards, at most 2 at a time.

- 6 completions, 2 pods in parallel, indexed completion mode (every pod receives its own index through `JOB_COMPLETION_INDEX`).
- At most 1 retry (`backoffLimit: 1`) and a hard deadline of 120 seconds for the whole Job.
- Pods never restart in place (`restartPolicy: Never`).
- One container `worker`, image `busybox:1.36.1`, running `sh -c 'echo shard=$JOB_COMPLETION_INDEX; sleep 3'`.

Write the manifest on your workstation and apply it. Wait until the Job has finished. Do not use `ttlSecondsAfterFinished`.
