# Installing an operator: the CRD first

## Approach
The half-done installation has everything but the CRD and the sample. The operator pod (`base:5000/notice-operator:{{tag}}`, ServiceAccount `notice-operator` with the verbs it needs) runs, but its log says it cannot list notices because the API server does not know the resource type: the CRD `notices.ops.cnlab.io` in `~/operator/crd.yaml` was never applied, so the sample cannot be created either (`no matches for kind "Notice"`). Apply the CRD, wait for it to be established, then apply `sample-notice.yaml`. Within a few seconds the operator writes ConfigMap `{{name}}-notice` and sets the Notice's status to Ready.

## What the verifier checks
The CRD is Established; Notice `{{name}}` has `status.phase: Ready`, ConfigMap `{{name}}-notice` has `message: {{message}}`, and the operator's log has `reconciled {{ns}}/{{name}}`. Guards: the Deployment still runs `base:5000/notice-operator:{{tag}}` with a complete rollout, the ServiceAccount may create ConfigMaps in `{{ns}}` but cannot read Secrets or create ClusterRoleBindings.

## Why shortcuts fail
Applying only the CRD leaves nothing to reconcile. Applying only the sample fails because the type does not exist. Binding cluster-admin is not needed and breaks the least-privilege guard.
