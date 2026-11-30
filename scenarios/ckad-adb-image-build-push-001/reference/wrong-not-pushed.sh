# Must FAIL: the image is built and tagged correctly but never pushed; the nodes cannot pull it.
@base cd /home/ubuntu/{{app}} && printf 'FROM docker.io/library/busybox:1.36.1\nCOPY serve.sh /usr/local/bin/serve.sh\nRUN chmod 0755 /usr/local/bin/serve.sh\nENV APP_VERSION={{version}}\nUSER {{uid}}\nCMD ["serve.sh"]\n' > Containerfile
@base cd /home/ubuntu/{{app}} && podman build -t base:5000/{{app}}:{{tag}} .
kubectl -n {{ns}} rollout restart deployment/{{app}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=60s
