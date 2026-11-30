# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n kube-system get configmap coredns -o yaml
kubectl -n {{old}}-v2 get services
kubectl -n kube-system patch configmap coredns --type merge -p '{"data":{"Corefile":".:53 {\n    errors\n    health {\n       lameduck 5s\n    }\n    ready\n    rewrite stop {\n       name regex ^(.*)\\.{{old}}\\.svc\\.cluster\\.local\\.$ {1}.{{old}}-v2.svc.cluster.local.\n       answer name ^(.*)\\.{{old}}-v2\\.svc\\.cluster\\.local\\.$ {1}.{{old}}.svc.cluster.local.\n    }\n    kubernetes cluster.local in-addr.arpa ip6.arpa {\n       pods insecure\n       fallthrough in-addr.arpa ip6.arpa\n       ttl 30\n    }\n    prometheus :9153\n    forward . /etc/resolv.conf {\n       max_concurrent 1000\n    }\n    cache 30\n    loop\n    reload\n    loadbalance\n}\n"}}'
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=120s
