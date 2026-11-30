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
mkdir -p "$T/ledger"
cat > "$T/ledger/Chart.yaml" <<'EOF_CHART'
apiVersion: v2
name: ledger
description: Small ledger front end
type: application
version: 1.2.0
appVersion: "2.53"
EOF_CHART
mkdir -p "$T/ledger"
cat > "$T/ledger/values.yaml" <<'EOF_CHART'
replicaCount: 1

image:
  repository: registry.k8s.io/e2e-test-images/agnhost
  tag: "2.53"

service:
  port: 80

settings:
  currency: EUR
  rounding: bankers
EOF_CHART
mkdir -p "$T/ledger/templates"
cat > "$T/ledger/templates/_helpers.tpl" <<'EOF_CHART'
{{- define "ledger.fullname" -}}
{{- printf "%s-ledger" .Release.Name | trunc 50 | trimSuffix "-" -}}
{{- end -}}

{{- define "ledger.selector" -}}
app.kubernetes.io/name: ledger
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}
EOF_CHART
mkdir -p "$T/ledger/templates"
cat > "$T/ledger/templates/configmap.yaml" <<'EOF_CHART'
apiVersion: v1
kind: ConfigMap
metadata:
  name: {{ include "ledger.fullname" . }}-config
data:
  {{- range $k, $v := .Values.settings }}
  {{ $k | upper }}: {{ $v | quote }}
  {{- end }}
EOF_CHART
mkdir -p "$T/ledger/templates"
cat > "$T/ledger/templates/service.yaml" <<'EOF_CHART'
apiVersion: v1
kind: Service
metadata:
  name: {{ include "ledger.fullname" . }}
spec:
  selector:
    {{- include "ledger.selector" . | nindent 4 }}
  ports:
    - port: {{ .Values.servcie.port }}
      targetPort: 8080
EOF_CHART
mkdir -p "$T/ledger/templates"
cat > "$T/ledger/templates/deployment.yaml" <<'EOF_CHART'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "ledger.fullname" . }}
spec:
  replicas: {{ .Values.replicaCount }}
  selector:
    matchLabels:
      {{- include "ledger.selector" . | nindent 6 }}
  template:
    metadata:
      labels:
        {{- include "ledger.selector" . | nindent 8 }}
    spec:
      containers:
        - name: web
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          args: ["netexec", "--http-port=8080"]
          envFrom:
            - configMapRef:
                name: {{ include "ledger.fullname" . }}-config
          ports:
            - containerPort: 8080
EOF_CHART
tar -C "$T" -cz . | wk 'rm -rf ~/charts && mkdir -p ~/charts && tar -C ~/charts -xz'
if wk 'helm lint ~/charts/ledger >/dev/null 2>&1'; then echo "the fixture chart unexpectedly lints" >&2; exit 1; fi
