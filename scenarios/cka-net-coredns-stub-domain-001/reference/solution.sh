# Hidden oracle. One kubectl command per line, replayed through the Tool Gateway.
kubectl -n kube-system get configmap coredns -o yaml
kubectl -n {{ns}}-dns get service,pods -o wide
kubectl -n kube-system patch configmap coredns --type merge -p '{"data":{"Corefile":"{{zone}}:53 {\n    errors\n    cache 30\n    forward . 10.96.{{oct}}.53\n}\n.:53 {\n    errors\n    health {\n       lameduck 5s\n    }\n    ready\n    kubernetes cluster.local in-addr.arpa ip6.arpa {\n       pods insecure\n       fallthrough in-addr.arpa ip6.arpa\n       ttl 30\n    }\n    prometheus :9153\n    forward . /etc/resolv.conf {\n       max_concurrent 1000\n    }\n    cache 30\n    loop\n    reload\n    loadbalance\n}\n"}}'
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=120s
