#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
N="$KA_NODE_EXEC"
wk() { "$N" -u base "$@"; }          # run a command on the candidate's workstation `base` as the ubuntu user

# `base` has no kubeconfig on the golden image: give the workstation the cluster-admin one (same as on cp-1)
"$N" cp-1 'cat /etc/kubernetes/admin.conf' | wk 'mkdir -p ~/.kube && cat > ~/.kube/config && chmod 600 ~/.kube/config'
wk 'helm version --short >/dev/null && kubectl version --client >/dev/null'
kubectl create namespace "$KA_P_NS" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/pulse"
cat > "$T/pulse/Chart.yaml" <<'EOF_CHART'
apiVersion: v2
name: pulse
description: A small HTTP responder that answers with a configurable greeting
type: application
version: 0.3.0
appVersion: "2.53"
EOF_CHART
mkdir -p "$T/pulse"
cat > "$T/pulse/values.yaml" <<'EOF_CHART'
replicaCount: 1

image:
  repository: registry.k8s.io/e2e-test-images/agnhost
  tag: "2.53"
  pullPolicy: IfNotPresent

service:
  port: 80

greeting: hello
region: unset

resources: {}
EOF_CHART
mkdir -p "$T/pulse/templates"
cat > "$T/pulse/templates/_helpers.tpl" <<'EOF_CHART'
{{- define "pulse.fullname" -}}
{{- printf "%s-pulse" .Release.Name | trunc 50 | trimSuffix "-" -}}
{{- end -}}

{{- define "pulse.selector" -}}
app.kubernetes.io/name: pulse
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}
EOF_CHART
mkdir -p "$T/pulse/templates"
cat > "$T/pulse/templates/deployment.yaml" <<'EOF_CHART'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "pulse.fullname" . }}
  labels:
    {{- include "pulse.selector" . | nindent 4 }}
    helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
spec:
  replicas: {{ .Values.replicaCount }}
  selector:
    matchLabels:
      {{- include "pulse.selector" . | nindent 6 }}
  template:
    metadata:
      labels:
        {{- include "pulse.selector" . | nindent 8 }}
    spec:
      containers:
        - name: web
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          args: ["netexec", "--http-port=8080"]
          env:
            - name: GREETING
              value: {{ .Values.greeting | quote }}
            - name: REGION
              value: {{ .Values.region | quote }}
          ports:
            - containerPort: 8080
          {{- with .Values.resources }}
          resources:
            {{- toYaml . | nindent 12 }}
          {{- end }}
EOF_CHART
mkdir -p "$T/pulse/templates"
cat > "$T/pulse/templates/service.yaml" <<'EOF_CHART'
apiVersion: v1
kind: Service
metadata:
  name: {{ include "pulse.fullname" . }}
  labels:
    {{- include "pulse.selector" . | nindent 4 }}
spec:
  selector:
    {{- include "pulse.selector" . | nindent 4 }}
  ports:
    - port: {{ .Values.service.port }}
      targetPort: 8080
EOF_CHART
tar -C "$T" -cz . | wk 'rm -rf ~/charts && mkdir -p ~/charts && tar -C ~/charts -xz'
# a first install that cannot succeed: --wait times out on pods that cannot pull their image and leaves status `failed`
wk "helm install $KA_P_REL ~/charts/pulse -n $KA_P_NS --set image.tag=$KA_P_BADTAG --wait --timeout 25s" || true
for i in $(seq 1 20); do
  kubectl -n "$KA_P_NS" get secret -l "owner=helm,name=$KA_P_REL,status=failed" -o name | grep -q . && break
  sleep 3
done
kubectl -n "$KA_P_NS" get secret -l "owner=helm,name=$KA_P_REL,status=failed" -o name | grep -q . || { echo "release is not failed" >&2; exit 1; }
