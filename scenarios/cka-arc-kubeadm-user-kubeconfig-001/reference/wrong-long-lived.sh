# Must FAIL: the kubeconfig is minted with the default one-year validity.
@cp-1 kubeadm kubeconfig user --client-name {{user}} --org {{grp}} > /home/ubuntu/{{user}}.conf
@cp-1 chmod 600 /home/ubuntu/{{user}}.conf
kubectl create clusterrolebinding {{user}}-review --clusterrole=view --group={{grp}}
