The Deployment `{{app}}` in namespace `{{ns}}` runs as root with default security settings. Its container prints the identity it runs with and the group that owns `/data` (an `emptyDir` volume).

Tighten it:
- **Pod level:** run as user `{{uid}}` and group `{{gid}}`, refuse to start a container that would run as root, make the group `{{fsg}}` own the volumes (so that group can use `/data`), add the supplemental group `{{sg}}`, and use the container runtime's default seccomp profile.
- **Container level:** do not allow privilege escalation, drop all Linux capabilities and add back only `NET_BIND_SERVICE`.

Keep the Deployment, image, command and volume as they are. After the rollout the container's output must show the new identity.
