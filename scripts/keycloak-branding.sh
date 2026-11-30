#!/usr/bin/env bash
# Apply the realm settings that go with the login theme (deploy/keycloak-theme): theme, display name, languages, no
# "Forgot password" link (there is no e-mail server: a forgotten password goes through the welcome page to an administrator).
# Runs kcadm inside the Keycloak pod with the pod's own bootstrap admin; needs KUBECONFIG of the host cluster. Idempotent.
set -euo pipefail
NS=kubearena-auth
POD=$(kubectl -n $NS get pod -l app=keycloak -o jsonpath='{.items[0].metadata.name}')
kubectl -n $NS exec "$POD" -- sh -c '
set -e
K=/opt/keycloak/bin/kcadm.sh
$K config credentials --server http://localhost:8080 --realm master --user "$KC_BOOTSTRAP_ADMIN_USERNAME" --password "$KC_BOOTSTRAP_ADMIN_PASSWORD" >/dev/null
$K update realms/kubearena -s loginTheme=kubearena -s displayName=KubeArena -s displayNameHtml=KubeArena \
  -s internationalizationEnabled=true -s "supportedLocales=[\"en\",\"ko\",\"vi\"]" -s defaultLocale=en -s resetPasswordAllowed=false
$K create roles -r kubearena -s name=kubearena-instructor -s "description=Runs classes and class exams in KubeArena" >/dev/null 2>&1 || true   # exists already: fine
echo "realm kubearena: theme, names, languages, instructor role set"
'
