"""User administration in the identity provider (Keycloak admin REST API).

The platform never stores passwords. Accounts, password hashes and the "must change password" flag live in
Keycloak; the platform only keeps username, email and its own progress data. It talks to Keycloak as the
confidential client `kubearena-admin-api`, whose service account holds only the realm-management roles
manage-users, view-users, query-users and view-realm.
"""
from __future__ import annotations

import time

import httpx

from .errors import ApiError


class KeycloakAdmin:
    def __init__(self, issuer: str, client_id: str, client_secret: str, admin_role: str = "", timeout: float = 10,
                 instructor_role: str = ""):
        # issuer: http://host:port/realms/<realm>  ->  admin base: http://host:port/admin/realms/<realm>
        base, _, realm = issuer.rstrip("/").rpartition("/realms/")
        self.token_url = f"{issuer.rstrip('/')}/protocol/openid-connect/token"
        self.admin = f"{base}/admin/realms/{realm}"
        self.client_id, self.client_secret, self.admin_role = client_id, client_secret, admin_role
        self.instructor_role = instructor_role
        self.http = httpx.Client(timeout=timeout)
        self._token, self._exp = None, 0.0

    # ---------------------------------------------------------------- plumbing
    def _bearer(self) -> dict:
        if not self._token or time.time() > self._exp - 30:
            r = self.http.post(self.token_url, data={"grant_type": "client_credentials", "client_id": self.client_id,
                                                     "client_secret": self.client_secret})
            if r.status_code != 200:
                raise ApiError("provider_error", "the identity provider refused the platform's admin client")
            j = r.json()
            self._token, self._exp = j["access_token"], time.time() + int(j.get("expires_in", 60))
        return {"Authorization": f"Bearer {self._token}"}

    def _req(self, method: str, path: str, **kw) -> httpx.Response:
        r = self.http.request(method, self.admin + path, headers=self._bearer(), **kw)
        if r.status_code == 409:
            raise ApiError("conflict", "a user with this username or email already exists")
        if r.status_code == 404:
            raise ApiError("not_found", "no such user")
        if r.status_code >= 400:
            detail = ""
            try:
                detail = r.json().get("errorMessage") or r.json().get("error_description") or ""
            except Exception:
                pass
            raise ApiError("invalid_request" if r.status_code == 400 else "provider_error",
                           f"identity provider: {detail or r.status_code}")
        return r

    def _find(self, username: str) -> dict:
        users = self._req("GET", "/users", params={"username": username, "exact": "true"}).json()
        if not users:
            raise ApiError("not_found", "no such user")
        return users[0]

    def _role_ids(self, role: str) -> set[str]:
        if not role:
            return set()
        r = self.http.get(f"{self.admin}/roles/{role}/users", headers=self._bearer(), params={"max": 1000})
        return {u["id"] for u in r.json()} if r.status_code == 200 else set()

    def _admin_ids(self) -> set[str]:
        return self._role_ids(self.admin_role)

    # ---------------------------------------------------------------- operations
    def list_users(self) -> list[dict]:
        users = self._req("GET", "/users", params={"max": 1000, "briefRepresentation": "false"}).json()
        admins, instructors = self._admin_ids(), self._role_ids(self.instructor_role)
        return [{"idp_id": u["id"], "instructor": u["id"] in instructors, "username": u["username"], "email": u.get("email"), "enabled": u.get("enabled", True),
                 "created_at_ms": u.get("createdTimestamp"), "idp_admin": u["id"] in admins,
                 "must_change_password": "UPDATE_PASSWORD" in (u.get("requiredActions") or [])}
                for u in users if not u["username"].startswith("service-account-")]

    def create_user(self, username: str, email: str | None, password: str, admin: bool = False) -> None:
        body = {"username": username, "enabled": True, "emailVerified": bool(email),
                "credentials": [{"type": "password", "value": password, "temporary": True}],
                "requiredActions": ["UPDATE_PASSWORD"]}
        if email:
            body["email"] = email
        self._req("POST", "/users", json=body)
        if admin:
            self.set_admin(username, True)

    def delete_user(self, username: str) -> None:
        self._req("DELETE", f"/users/{self._find(username)['id']}")

    def reset_password(self, username: str, password: str, temporary: bool = True) -> None:
        uid = self._find(username)["id"]
        self._req("PUT", f"/users/{uid}/reset-password", json={"type": "password", "value": password, "temporary": temporary})

    def user_exists(self, username: str) -> bool:
        users = self._req("GET", "/users", params={"username": username, "exact": "true"}).json()
        return bool(users)

    def set_role(self, username: str, role_name: str, on: bool) -> None:
        if not role_name:
            raise ApiError("invalid_request", "this role is not configured")
        uid = self._find(username)["id"]
        role = self._req("GET", f"/roles/{role_name}").json()
        self._req("POST" if on else "DELETE", f"/users/{uid}/role-mappings/realm",
                  json=[{"id": role["id"], "name": role["name"]}])

    def set_admin(self, username: str, admin: bool) -> None:
        self.set_role(username, self.admin_role, admin)

    def set_instructor(self, username: str, on: bool) -> None:
        self.set_role(username, self.instructor_role, on)

    def set_enabled(self, username: str, enabled: bool) -> None:
        user = self._find(username)
        self._req("PUT", f"/users/{user['id']}", json={"enabled": enabled})
