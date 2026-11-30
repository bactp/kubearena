# Must FAIL: the flag is rewritten to disable another controller; ReplicaSets still get no pods.
@cp-1 sed -i 's#- --controllers=\*,-replicaset$#- --controllers=*,-deployment#' /etc/kubernetes/manifests/kube-controller-manager.yaml
@cp-1 sleep 60
