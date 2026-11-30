The Deployment `{{app}}` in namespace `{{ns}}` (container `web`, image `busybox:1.36.1`) already runs BusyBox `httpd` in the foreground on port {{port}}, serving the directory `/srv/www` (an `emptyDir` volume named `content`), but there is no page in that directory yet, so its Service `{{app}}` (port 80 to container port {{port}}) answers 404. Leave the `command`, `args` and the volume as they are. Reconfigure the existing Deployment (do not delete it, keep 2 replicas) as follows:

- **Environment:** a variable `BANNER` with the value `{{banner}}`, and a variable `POD_NAME` that receives the pod's own name from the Kubernetes API (not hard-coded).
- **Start hook:** when the container starts, a `postStart` hook writes the page `/srv/www/index.html`, built from those two variables, with the content `<BANNER> served by <POD_NAME>`. The page must come from the hook, not from the main command.
- **Stop hook:** before the container is stopped, a `preStop` hook waits {{drain}} seconds so that in-flight requests can finish, and the pod gives the container {{grace}} seconds in total to shut down.

When you are done, `http://{{app}}.{{ns}}.svc.cluster.local/` returns for example `{{banner}} served by {{app}}-6d4b9c7f8-abcde`.
