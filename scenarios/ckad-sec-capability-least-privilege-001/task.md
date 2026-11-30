A security review hardened the `{{app}}` Deployment in namespace `{{ns}}` by dropping all Linux capabilities of its
container. Since then its pods keep crashing and Service `{{app}}` (port 80) no longer answers.

Make the application serve again with the least privilege that works:
- the container keeps listening on port 80;
- it holds exactly one Linux capability, the one it needs for that; all others stay dropped;
- privilege escalation stays disallowed and the container is not privileged.

Do not change the container image, its command or its ports, and do not change the Service.
