The Deployment `{{app}}` in namespace `{{ns}}` currently uses the namespace's default ServiceAccount. Change that:

1. Create a ServiceAccount `{{sa}}` that does not automount an API token by default.
2. Run the Deployment's pods as `{{sa}}`.
3. Give the pods a short-lived token meant for another service: a **projected** service account token with audience `{{aud}}`, a lifetime of 3600 seconds, written to the file `token` in the directory `/var/run/tokens` inside the container.

When the new pod is running, its log must show `projected=yes` and `default=none` (the container reports whether the projected file is present and whether the default token directory exists). Keep the same Deployment, container image and command.
