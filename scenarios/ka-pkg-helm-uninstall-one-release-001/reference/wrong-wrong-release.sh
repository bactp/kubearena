# Must FAIL: the other release is uninstalled by mistake, and the one to retire is left behind.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm uninstall {{keep}} -n {{ns}}
