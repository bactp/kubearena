# KubeArena platform image: API + dashboard + the scenario catalogue. Built with `scripts/build-image.sh`.
# The KubeVirt provider runs inside this image and drives the sandbox VMs with kubectl and ssh.
# (The image used for the paper also contained an offline copy of the Kubernetes documentation and learning content
# for the web dashboard; neither is used by the agent benchmark, and both are left out of this artifact.)
FROM python:3.12-slim
ARG KUBECTL_VERSION=v1.35.9
RUN apt-get update && apt-get install -y --no-install-recommends openssh-client curl ca-certificates bash \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL -o /usr/local/bin/kubectl "https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/amd64/kubectl" \
    && chmod 0755 /usr/local/bin/kubectl
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .
COPY scenarios ./scenarios
COPY schemas ./schemas
COPY catalog ./catalog
COPY web ./web
ENV KA_ROOT=/app KA_BIN=/usr/local/bin KA_SCENARIOS_DIR=/app/scenarios KA_WEB_DIR=/app/web \
    KA_CATALOG_FILE=/app/catalog/available.txt KA_WORK_DIR=/var/run/kubearena KA_DB_URL=sqlite:////data/kubearena.db \
    PYTHONUNBUFFERED=1
RUN useradd -u 10001 -m kubearena && mkdir -p /data /var/run/kubearena && chown -R kubearena /data /var/run/kubearena
USER 10001
EXPOSE 8000
CMD ["kubearena", "serve", "--host", "0.0.0.0", "--port", "8000"]
