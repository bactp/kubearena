# Must FAIL: a token is created but nobody runs the join on the worker.
@cp-1 kubeadm token create abcdef.0123456789abcdef --ttl 1h
