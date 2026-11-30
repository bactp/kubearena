The CronJob `{{app}}-report` in namespace `{{ns}}` produces a report line, but the Jobs created from it would never finish:
its job template points at an image tag that does not exist.

1. Repair the CronJob itself so that its future runs work: the container must use the image `busybox:1.36.1`.
2. Prove it: trigger one run right now as a Job named `{{job}}`, created from the CronJob's template, and let it complete
   (its log must contain the report line).

Do not change the CronJob's schedule or concurrency policy.
