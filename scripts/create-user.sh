#!/usr/bin/env bash
# Create (or reset the password of) a user in the bundled Keycloak realm `kubearena`.
#   KUBECONFIG=<management-cluster-kubeconfig> scripts/create-user.sh <username>          # asks for the password
#   KA_USER_PASSWORD=... scripts/create-user.sh <username>                    # non-interactive
# Platform admins are the usernames in KA_ADMIN_USERS (ConfigMap kubearena-platform), not a Keycloak role.
set -euo pipefail
user="${1:?usage: create-user.sh <username>}"
if [ -z "${KA_USER_PASSWORD:-}" ]; then read -r -s -p "password for $user: " KA_USER_PASSWORD; echo; fi
admin_pw="$(kubectl -n kubearena-auth get secret keycloak-admin -o jsonpath='{.data.password}' | base64 -d)"
kc() { kubectl -n kubearena-auth exec -i deploy/keycloak -- /opt/keycloak/bin/kcadm.sh "$@"; }
kc config credentials --server http://localhost:8080 --realm master --user kcadmin --password "$admin_pw" >/dev/null
if [ -z "$(kc get users -r kubearena -q "username=$user" -q exact=true --fields id --format csv --noquotes)" ]; then
  kc create users -r kubearena -s "username=$user" -s enabled=true -s emailVerified=true -s "email=$user@kubearena.local" \
     -s "firstName=$user" -s lastName=KubeArena >/dev/null
  echo "created $user"
fi
kc set-password -r kubearena --username "$user" --new-password "$KA_USER_PASSWORD"
echo "password set for $user"
