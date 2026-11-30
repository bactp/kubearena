"""Client for the KubeArena agent API (see docs/architecture.md). Standard library only, so a harness anywhere can copy this file.

    c = Client("http://127.0.0.1:8080", token)
    run = c.create_run(name="gpt-5-mini baseline", scenarios=["ka-net-service-endpoint-repair-001"],
                       labels={"model": "gpt-5-mini", "harness": "my-loop"}, config={"max_steps": 40})
    while True:
        task = c.next(run["id"])                 # starts the next task; long-polls until it is ACTIVE
        if task.get("done"): break
        ...                                      # c.exec(run_id, "kubectl get pods"), c.check(...)
        c.submit(run["id"], "what I did")
    print(c.results(run["id"])["summary"])
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request


class ApiError(Exception):
    def __init__(self, status: int, code: str, detail: str):
        super().__init__(f"{status} {code}: {detail}")
        self.status, self.code, self.detail = status, code, detail


class Client:
    def __init__(self, base_url: str, token: str, timeout: float = 400.0):
        self.base, self.token, self.timeout = base_url.rstrip("/"), token, timeout

    def _req(self, method: str, path: str, body: dict | None = None, timeout: float | None = None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
                return json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            try:
                j = json.loads(e.read())
            except Exception:
                j = {}
            raise ApiError(e.code, j.get("error", "http_error"), j.get("detail", e.reason)) from None

    # identity and catalogue
    def me(self): return self._req("GET", "/api/agent/me")
    def scenarios(self, **q):
        qs = "&".join(f"{k}={v}" for k, v in q.items() if v is not None)
        return self._req("GET", "/api/agent/scenarios" + (f"?{qs}" if qs else ""))

    # runs
    def create_run(self, **body): return self._req("POST", "/api/agent/runs", body)
    def run(self, rid): return self._req("GET", f"/api/agent/runs/{rid}")
    def runs(self): return self._req("GET", "/api/agent/runs")
    def abort(self, rid): return self._req("POST", f"/api/agent/runs/{rid}/abort")
    def results(self, rid): return self._req("GET", f"/api/agent/runs/{rid}/results")
    def trace(self, rid, index=None):
        return self._req("GET", f"/api/agent/runs/{rid}/trace" + (f"?index={index}" if index is not None else ""))

    # one task
    def next(self, rid, wait_active: bool = True, max_wait: float = 600.0, retry_capacity: bool = True):
        """Start the next task. Returns {"done": true, ...} when the run is complete, otherwise the task view once ACTIVE.
        Retries while the platform has no room (capacity_exceeded) and while the sandbox is being provisioned."""
        deadline = time.monotonic() + max_wait
        while True:
            try:
                out = self._req("POST", f"/api/agent/runs/{rid}/next?wait=60")
                break
            except ApiError as e:
                if e.code == "capacity_exceeded" and retry_capacity and time.monotonic() < deadline:
                    time.sleep(15)
                    continue
                raise
        while wait_active and not out.get("done") and out.get("state") not in ("ACTIVE", "NO_TASK"):
            if time.monotonic() > deadline:
                raise TimeoutError("the task did not become ACTIVE in time")
            out = self._req("GET", f"/api/agent/runs/{rid}/current?wait=60")
        if out.get("state") == "NO_TASK" and out.get("last", {}) and out["last"].get("termination") == "invalid_setup":
            return self.next(rid, wait_active, max(deadline - time.monotonic(), 1), retry_capacity)   # skip the broken one
        return out

    def current(self, rid, wait: int = 0): return self._req("GET", f"/api/agent/runs/{rid}/current?wait={wait}")

    def exec(self, rid, command: str, target: str = "base", timeout: int | None = None):
        return self._req("POST", f"/api/agent/runs/{rid}/exec", {"target": target, "command": command, "timeout": timeout})

    def check(self, rid, wait: bool = True): return self._req("POST", f"/api/agent/runs/{rid}/check", {"wait": wait})
    def submit(self, rid, summary: str | None = None): return self._req("POST", f"/api/agent/runs/{rid}/submit", {"summary": summary})
