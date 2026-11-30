# Immutable Job fields

## Root cause
`spec.completions` of a non-indexed Job (and the pod template) cannot be changed after creation, so the API rejects a patch.

## Approach
Export the Job, drop server-generated fields, set `completions: 5` and `parallelism: 5`, keep labels, image and command, then `kubectl replace --force -f` (delete and create). Wait for `Complete`.

## What the verifier checks
`completions` and `parallelism` equal 5; the Job is Complete with 5 succeeded pods (so a new run happened); label, image and command are preserved.

## Why shortcuts fail
A patch is rejected; a Job under a new name leaves the original unchanged; a rebuilt manifest without labels breaks the identity guard.
