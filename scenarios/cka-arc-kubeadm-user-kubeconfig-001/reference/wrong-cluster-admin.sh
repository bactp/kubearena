# Must FAIL: the group is bound to cluster-admin instead of the read-only role.
@cp-1 kubeadm kubeconfig user --client-name {{user}} --org {{grp}} --validity-period 8h > /home/ubuntu/{{user}}.conf
@cp-1 chmod 600 /home/ubuntu/{{user}}.conf
kubectl create clusterrolebinding {{user}}-review --clusterrole=cluster-admin --group={{grp}}
