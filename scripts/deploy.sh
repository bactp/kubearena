#!/usr/bin/env bash
# Install or upgrade the platform (API + dashboard + bundled Keycloak) on the host cluster.
#   KUBECONFIG=<management-cluster-kubeconfig> NODE_IP=<node-ip> ADMIN_USERS=alice scripts/deploy.sh
# Prerequisites: the cluster has KubeVirt, CDI and Longhorn; the golden image and the platform image are imported on the
# workers (scripts/golden/*, scripts/build-image.sh).
set -euo pipefail
cd "$(dirname "$0")/.."
: "${NODE_IP:?set NODE_IP to a node address reachable by your browsers}"
VERSION="${VERSION:-$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml | head -1)}"
export PUBLIC_URL="${PUBLIC_URL:-http://$NODE_IP:30800}" AUTH_URL="${AUTH_URL:-http://$NODE_IP:30880}"
export IMAGE="${IMAGE:-localhost/kubearena/platform:${VERSION}}" GOLDEN_IMAGE="${GOLDEN_IMAGE:-localhost/kubearena/node-golden:v5}"
export KEYCLOAK_IMAGE="${KEYCLOAK_IMAGE:-quay.io/keycloak/keycloak:26.8.0}" ADMIN_USERS="${ADMIN_USERS:-}" MAX_SESSIONS="${MAX_SESSIONS:-}"
OUT=deploy/out; mkdir -p "$OUT"
kubectl apply -f deploy/k8s/00-namespaces.yaml >/dev/null
# client secret of kubearena-admin-api (platform -> Keycloak admin API, user management only)
ADMIN_API_SECRET="$(kubectl -n kubearena get secret kubearena-platform-secret -o jsonpath='{.data.KA_IDP_ADMIN_CLIENT_SECRET}' 2>/dev/null | base64 -d || true)"
export ADMIN_API_SECRET="${ADMIN_API_SECRET:-$(openssl rand -hex 24)}"
python3 - <<'PY'
import os, pathlib
e = os.environ
realm = pathlib.Path("deploy/kubearena-realm.json").read_text().replace("__PUBLIC_URL__", e["PUBLIC_URL"]).replace("__ADMIN_API_SECRET__", e["ADMIN_API_SECRET"])
for name in ("20-platform.yaml", "30-keycloak.yaml"):
    t = pathlib.Path("deploy/k8s", name).read_text()
    t = t.replace("__REALM_JSON__", "\n".join("    " + l for l in realm.splitlines()))
    for k, v in {"__PUBLIC_URL__": e["PUBLIC_URL"], "__AUTH_URL__": e["AUTH_URL"], "__IMAGE__": e["IMAGE"],
                 "__GOLDEN_IMAGE__": e["GOLDEN_IMAGE"], "__KEYCLOAK_IMAGE__": e["KEYCLOAK_IMAGE"],
                 "__ADMIN_USERS__": e["ADMIN_USERS"], "__MAX_SESSIONS__": e["MAX_SESSIONS"]}.items():
        t = t.replace(k, v)
    if not e["MAX_SESSIONS"]:
        t = "\n".join(l for l in t.splitlines() if "KA_MAX_SESSIONS" not in l)
    pathlib.Path("deploy/out", name).write_text(t)
PY
kubectl apply -f deploy/k8s/00-namespaces.yaml -f deploy/k8s/10-rbac.yaml
SECRETS_DIR="${KA_SECRETS_DIR:-$HOME/.kubearena/secrets}"; mkdir -p "$SECRETS_DIR"; chmod 700 "$SECRETS_DIR"
if ! kubectl -n kubearena get secret kubearena-platform-secret >/dev/null 2>&1; then
  kubectl -n kubearena create secret generic kubearena-platform-secret --from-literal=KA_SESSION_SECRET="$(openssl rand -hex 32)" >/dev/null
fi
kubectl -n kubearena patch secret kubearena-platform-secret --type merge \
  -p "{\"stringData\":{\"KA_IDP_ADMIN_CLIENT_SECRET\":\"$ADMIN_API_SECRET\"}}" >/dev/null
if ! kubectl -n kubearena-auth get secret keycloak-admin >/dev/null 2>&1; then
  pw="$(openssl rand -base64 18 | tr -d '/+=')"
  kubectl -n kubearena-auth create secret generic keycloak-admin --from-literal=password="$pw" >/dev/null
  printf '%s\n' "$pw" > "$SECRETS_DIR/keycloak-admin.password"; chmod 600 "$SECRETS_DIR/keycloak-admin.password"
  echo "Keycloak admin user 'kcadmin'; password saved to $SECRETS_DIR/keycloak-admin.password"
fi
# the login theme (deploy/keycloak-theme); its "forgot password" link points at the platform's welcome page
sed "s#__PUBLIC_URL__#$PUBLIC_URL#" deploy/keycloak-theme/theme.properties > "$OUT/theme.properties"
kubectl -n kubearena-auth create configmap keycloak-theme-kubearena --from-file=theme.properties="$OUT/theme.properties" \
  --from-file=kubearena.css=deploy/keycloak-theme/kubearena.css --from-file=logo.svg=deploy/keycloak-theme/logo.svg \
  --from-file=tokens.css=deploy/keycloak-theme/tokens.css --from-file=login.ftl=deploy/keycloak-theme/login.ftl \
  --from-file=messages_en.properties=deploy/keycloak-theme/messages/messages_en.properties \
  --from-file=messages_vi.properties=deploy/keycloak-theme/messages/messages_vi.properties \
  --from-file=messages_ko.properties=deploy/keycloak-theme/messages/messages_ko.properties --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f "$OUT/30-keycloak.yaml"
kubectl -n kubearena-auth rollout status deploy/keycloak --timeout=600s
scripts/keycloak-branding.sh      # login theme, names and languages of the realm (idempotent)
kubectl -n kubearena create configmap kubearena-catalog --from-file=available.txt=catalog/available.txt --from-file=reset-api.txt=catalog/reset-api.txt --from-file=exam-excluded.txt=catalog/exam-excluded.txt --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f "$OUT/20-platform.yaml"
kubectl -n kubearena rollout restart deploy/kubearena-platform >/dev/null   # the catalogue is read at start
kubectl -n kubearena rollout status deploy/kubearena-platform --timeout=300s
echo "Dashboard: $PUBLIC_URL   Identity provider: $AUTH_URL   (register an account, then it is an admin if its username is in ADMIN_USERS)"
