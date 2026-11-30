# API server that crash-loops on a missing file

## Approach
The kubelet starts the API server from a static pod manifest; a flag naming a file that does not exist makes the process exit right after it starts, and the kubelet restarts it with a growing back-off. `crictl ps -a --name kube-apiserver` shows the series of exited containers; `crictl logs` on the newest prints the error that names the file, and `crictl inspect` shows the exit code (1, the process failed its own startup validation, as opposed to 137 for a kill). The fix is the manifest: `--client-ca-file` must point at the cluster CA, `/etc/kubernetes/pki/ca.crt`.

## What the verifier checks
The report file has exit code 1 and the exact missing path; the manifest flag is corrected; `/readyz` answers `ok` and a kube-apiserver container is running (all through `admin.conf` and `crictl` on the node, because the API is down while the fault is present). Guards: no file was created under the missing name, `ca.crt` and the etcd manifest are untouched, the other apiserver flags are intact, the marker ConfigMap survives.

## Why shortcuts fail
Copying the CA to the missing name restores the API but leaves the wrong flag and no report; a report without the repair leaves the API down; a repair with a guessed report fails the report checks.
