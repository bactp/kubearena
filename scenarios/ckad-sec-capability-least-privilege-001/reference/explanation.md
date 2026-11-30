# Least-privilege capabilities

## Approach
The logs show `bind: Permission denied`: the pod sets `net.ipv4.ip_unprivileged_port_start=1024` (containerd's default for pods is 0) and drops all capabilities, so even root cannot bind port 80. The capability for
ports below 1024 is `NET_BIND_SERVICE`. Add it next to the drop (`capabilities: {drop: [ALL], add: [NET_BIND_SERVICE]}`);
the runtime applies the drop first, so the container ends up with that one capability. Then `rollout status`.

## What the verifier checks
Behaviour, not field names: the app's page reports what the running process sees. Through the Service, five times, the
page must read `port=80 unpriv_start=<n> nnp=1 capbnd=0000000000000400` (no_new_privs set, bounding set = only `NET_BIND_SERVICE`), and the
rollout must be complete. Guards: the container is not privileged, image, command and ports are unchanged, and the
Service ports and selector are unchanged.

## Why shortcuts fail
Removing the drop or running privileged brings the app back with many capabilities (bounding set not `0x400`); adding
an extra capability changes the bounding set too; moving the app to an unprivileged port changes the command and the
Service, which are guarded. Removing the sysctl instead makes the bind work with no capability at all (bounding set 0), which the task rules out (exactly one capability); removing it and adding the capability is accepted.
