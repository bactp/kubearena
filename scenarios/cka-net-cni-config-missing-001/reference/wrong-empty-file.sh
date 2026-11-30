# Must FAIL: an empty file is put in place; the runtime has no usable network configuration.
@w-1 touch /etc/cni/net.d/10-calico.conflist
@w-1 sleep 30
