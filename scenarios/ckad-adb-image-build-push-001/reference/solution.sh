# Hidden oracle. `@base cmd` runs as root on the workstation, plain lines are kubectl through the gateway.
@base cd /home/ubuntu/{{app}} && printf 'FROM docker.io/library/busybox:1.36.1\nCOPY serve.sh /usr/local/bin/serve.sh\nRUN chmod 0755 /usr/local/bin/serve.sh\nENV APP_VERSION={{version}}\nUSER {{uid}}\nEXPOSE 8080\nCMD ["serve.sh"]\n' > Containerfile
@base cd /home/ubuntu/{{app}} && podman build -t base:5000/{{app}}:{{tag}} .
@base podman push base:5000/{{app}}:{{tag}}
@base curl -s http://base:5000/v2/{{app}}/tags/list
kubectl -n {{ns}} rollout restart deployment/{{app}}
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
