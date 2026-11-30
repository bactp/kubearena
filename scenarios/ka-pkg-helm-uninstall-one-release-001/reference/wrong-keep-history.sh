# Must FAIL: `--keep-history` removes the objects but leaves the release record as `uninstalled`.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm uninstall {{old}} -n {{ns}} --keep-history
