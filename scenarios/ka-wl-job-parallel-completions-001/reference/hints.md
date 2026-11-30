# Hints
1. `kubectl create job --help` lists the flags it supports. Does it include completions or parallelism? Use `kubectl explain job.spec` to find the field names.
2. Indexed jobs set `spec.completionMode: Indexed`; the index is exposed as the env var `JOB_COMPLETION_INDEX`.
3. Generate a skeleton with `kubectl create job NAME --image=busybox:1.36.1 --dry-run=client -o yaml -- sh -c '...'`, edit it in vim and apply it.
4. These Job spec fields cannot be changed after creation; if you apply a wrong one, delete the Job and apply again.
