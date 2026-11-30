# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm list -n {{ns}}
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm uninstall {{old}} -n {{ns}}
@base export KUBECONFIG=/home/ubuntu/.kube/config; helm list -n {{ns}} --all
kubectl -n {{ns}} get deploy,svc,cm
