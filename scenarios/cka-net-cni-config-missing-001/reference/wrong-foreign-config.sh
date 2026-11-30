# Must FAIL: a hand-written configuration of another plugin replaces the Calico one.
@w-1 printf '{"cniVersion":"0.4.0","name":"hand","plugins":[{"type":"bridge","bridge":"cni0","isGateway":true,"ipMasq":true,"ipam":{"type":"host-local","subnet":"10.77.0.0/24"}}]}\n' > /etc/cni/net.d/10-calico.conflist
@w-1 sleep 30
