# Hidden oracle. `@host command` runs as root on that host (backend vm); other lines are kubectl through the gateway.
@cp-1 kubeadm kubeconfig user --client-name {{user}} --org {{grp}} --validity-period 8h > /home/ubuntu/{{user}}.conf
@cp-1 chmod 600 /home/ubuntu/{{user}}.conf
kubectl create clusterrolebinding {{user}}-review --clusterrole=view --group={{grp}}
@cp-1 kubectl --kubeconfig /home/ubuntu/{{user}}.conf auth can-i list pods --all-namespaces
