# Must FAIL: a correct image, but pushed as :latest instead of the requested tag; the Deployment is pointed at it.
@base cd /home/ubuntu/{{app}} && printf 'FROM docker.io/library/busybox:1.36.1\nCOPY serve.sh /usr/local/bin/serve.sh\nRUN chmod 0755 /usr/local/bin/serve.sh\nENV APP_VERSION={{version}}\nUSER {{uid}}\nCMD ["serve.sh"]\n' > Containerfile
@base cd /home/ubuntu/{{app}} && podman build -t base:5000/{{app}}:latest .
@base podman push base:5000/{{app}}:latest
kubectl -n {{ns}} set image deployment/{{app}} {{app}}=base:5000/{{app}}:latest
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
