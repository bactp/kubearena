# Must FAIL: a self-signed certificate with the new names replaces the serving certificate; it is not issued by the cluster CA.
@cp-1 openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj /CN=kube-apiserver -addext subjectAltName=DNS:kubernetes,DNS:kubernetes.default.svc,DNS:cp-1,IP:10.96.0.1,DNS:{{altname}},IP:{{altip}} -keyout /etc/kubernetes/pki/apiserver.key -out /etc/kubernetes/pki/apiserver.crt
@cp-1 sleep 40
