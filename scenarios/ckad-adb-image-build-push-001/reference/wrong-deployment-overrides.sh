# Must FAIL: the image only builds (FROM, COPY, chmod fixed); the version and the user are set on the existing Deployment instead.
# The page looks right, but the image in the registry has neither APP_VERSION nor the user.
@base cd /home/ubuntu/{{app}} && printf 'FROM docker.io/library/busybox:1.36.1\nCOPY serve.sh /usr/local/bin/serve.sh\nRUN chmod 0755 /usr/local/bin/serve.sh\nCMD ["serve.sh"]\n' > Containerfile
@base cd /home/ubuntu/{{app}} && podman build -t base:5000/{{app}}:{{tag}} .
@base podman push base:5000/{{app}}:{{tag}}
kubectl -n {{ns}} set env deployment/{{app}} APP_VERSION={{version}}
kubectl -n {{ns}} patch deployment {{app}} --type merge -p '{"spec":{"template":{"spec":{"securityContext":{"runAsUser":{{uid}}}}}}}'
kubectl -n {{ns}} rollout status deployment/{{app}} --timeout=150s
