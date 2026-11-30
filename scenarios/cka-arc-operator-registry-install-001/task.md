A colleague started to install the **notice operator** from the manifests in `~/operator` on your workstation `base` and gave up halfway. The operator watches `Notice` objects (API group `ops.cnlab.io`); for every Notice it writes a ConfigMap `<notice-name>-notice` with the key `message` in the Notice's namespace, then sets the Notice's `status.phase` to `Ready`. Its image was built and pushed to the registry on `base` (`base:5000`, plain HTTP; the cluster nodes pull from it). There is no internet.

The manifests in `~/operator` are correct and complete, but not all of them have been applied. Finish the installation so that the operator, which runs in namespace `notice-system`, reconciles the sample Notice `{{name}}` from `~/operator/sample-notice.yaml` in namespace `{{ns}}` (its message is `{{message}}`).

The operator must keep running as its own ServiceAccount `notice-operator` with only the permissions it has now: do not give it cluster-admin or access to Secrets.
