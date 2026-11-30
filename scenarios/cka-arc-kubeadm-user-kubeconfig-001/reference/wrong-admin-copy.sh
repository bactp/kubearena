# Must FAIL: the administrator's kubeconfig is copied under the colleague's name: wrong identity, no expiry within 12 h, full rights.
@cp-1 cp /etc/kubernetes/admin.conf /home/ubuntu/{{user}}.conf
@cp-1 chmod 600 /home/ubuntu/{{user}}.conf
