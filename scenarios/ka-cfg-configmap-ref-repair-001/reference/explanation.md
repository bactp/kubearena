# ConfigMap key reference that does not resolve

## Root cause
`SETTING` references key `LOG_LEVEL`, but the ConfigMap key is `log_level` (keys are case sensitive). The kubelet cannot build the container environment, so the pods stay in `CreateContainerConfigError`.

## Approach
`kubectl -n {{ns}} describe pod` (event: `couldn't find key LOG_LEVEL in ConfigMap {{ns}}/{{app}}-settings`),
`kubectl get configmap {{app}}-settings -o yaml` to see the real keys, then one strategic-merge patch that corrects the `valueFrom.configMapKeyRef.key` of `SETTING`
(containers and env entries are merged by `name`), then `rollout status`.

## What the verifier checks
Five HTTP requests return `{{level}} {{mode}}`; rollout complete; ConfigMap data unchanged; neither env entry carries a literal `value`.

## Why shortcuts fail
`kubectl set env SETTING=... MODE=...` produces correct output but hard-codes the values (guard). Adding a `LOG_LEVEL` key alters the ConfigMap (guard).
