The `{{app}}` Deployment in namespace `{{ns}}` reads an API token from the file `/etc/creds/token`, which comes from the
Secret `{{app}}-creds`. The container keeps logging `READ denied`.

Make the application able to read the token.

Constraints:
- The container must keep running as the non-root user it already runs as.
- The files must not become readable by everyone: keep the mode no more open than owner and group read (0440).
- Keep using the Secret as a mounted volume; do not change the Secret.
