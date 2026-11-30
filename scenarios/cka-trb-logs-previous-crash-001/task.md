The `{{app}}` application in namespace `{{ns}}` was deployed a few minutes ago. Its pod is Running and Ready, but the page served by the Service `{{app}}` says `mode=safe`: the application fell back to built-in defaults after its first start failed.

Find out why the normal start failed and repair the configuration in the ConfigMap `{{app}}-settings`: `MAX_BATCH` must be set to the **largest** value the application accepts. Then make the application run in normal mode, with a pod that has not restarted.

Do not change the Deployment's pod spec (command, environment, volumes, probes) or the Service.
