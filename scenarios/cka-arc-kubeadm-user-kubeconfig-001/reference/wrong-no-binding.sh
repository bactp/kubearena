# Must FAIL: a correct short-lived kubeconfig, but nothing grants the group any access.
@cp-1 kubeadm kubeconfig user --client-name {{user}} --org {{grp}} --validity-period 8h > /home/ubuntu/{{user}}.conf
@cp-1 chmod 600 /home/ubuntu/{{user}}.conf
