# Hints
1. An API server that has "forgotten" every object, including the RBAC binding of the admin kubeconfig, usually talks to an etcd that has no data. Is etcd running (`sudo crictl ps --name etcd`), and since when?
2. Where does etcd keep its data? `--data-dir` in `/etc/kubernetes/manifests/etcd.yaml` is a path inside the container; follow the `volumeMounts` to the `volumes` section to see which host directory is mounted there. Compare the size of `/var/lib/etcd` with that host directory.
3. Point the `etcd-data` volume back at `/var/lib/etcd`. The kubelet recreates the static pod by itself. If `kubectl` still shows stale or forbidden answers afterwards, restart the API server container (`sudo crictl stop <id>`); it rebuilds its caches from etcd.
