# Must FAIL: the manifest is moved correctly on w-1, but the control-plane copy is only "removed" by deleting its mirror pod, which the kubelet recreates.
@w-1 mv /etc/kubernetes/manifests/{{name}}.yaml /etc/kubernetes/{{dir}}/{{name}}.yaml
kubectl -n {{ns}} delete pod {{name}}-cp-1
@cp-1 sleep 30
