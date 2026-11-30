# Forbidden because of a wrong API group

## Root cause
The Role lists `deployments` and `deployments/scale` under `apiGroups: [""]` (the core group). Deployments are in the `apps` group, so no rule matches. The RoleBinding already binds the Role to the right ServiceAccount.

## Approach
Use `kubectl auth can-i <verb> deployments.apps --as=system:serviceaccount:{{ns}}:{{sa}}` to reproduce; inspect the Role with `get -o yaml` and `kubectl api-resources` (APIVERSION column) to find the group;
patch rules[0] and rules[1] `apiGroups` to `["apps"]`.

## What the verifier checks
can-i allows get/list/patch deployments and update deployments/scale in `{{ns}}`; denies delete deployments, get secrets, patch deployments in kube-system, create pods.

## Why shortcuts fail
cluster-admin fails the deny checks. Fixing only the first rule leaves `scale` forbidden.
