# Hints
1. `helm list -n NS` shows the releases in a namespace. Helm commands act on the namespace of your kubeconfig context unless you pass `-n`.
2. `helm uninstall RELEASE -n NS` removes every object the release created and, by default, its stored revisions.
3. Check the result with `helm list -n NS --all` (an uninstalled release kept with `--keep-history` still appears) and with `kubectl -n NS get all,cm,secret`.
