"""KubeVirtProvider: one namespace per session, VMs from a golden containerDisk image, a kubeadm cluster inside.

The provider is meant to run INSIDE the platform pod (namespace `kubearena`): that is the only place the session
NetworkPolicies let it reach the VMs (ssh to `base`, the cluster API of the node). It needs the `kubectl` and
`ssh` binaries and the pod's ServiceAccount (see deploy/k8s).

Per session (namespace `ka-s-<id>`):
  base  - the candidate's entry host (ssh from the terminal gateway)
  cp-1  - kubeadm control plane (untainted when there are no workers)
  cp-N  - further control planes when the topology asks for HA (stacked etcd; haproxy on `base` is the endpoint
          `k8s-api:6443`)
  w-N   - optional workers
Everything boots from the same read-only image; writes live in a copy-on-write layer that is discarded when the VM
is deleted, so "reset by recreation" is simply delete + create.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .base import Capacity, SandboxRef, SandboxSpec, Target

PROBE_NS, PROBE_POD, PROBE_IMAGE = "ka-probe", "probe", "busybox:1.36.1"
GIB = 1024  # MiB


@dataclass
class KubeVirtSettings:
    image: str = "localhost/kubearena/node-golden:v5"
    platform_ns: str = "kubearena"
    kubectl: str = "kubectl"
    ssh: str = "ssh"
    ssh_keygen: str = "ssh-keygen"
    kubeconfig: str | None = None          # None: in-cluster ServiceAccount
    work_dir: Path = Path("/var/run/kubearena")
    base: tuple[int, str] = (1, "1Gi")     # (vCPU, memory)
    cp: tuple[int, str] = (2, "3Gi")
    ha_cp: tuple[int, str] = (2, "2Gi")   # each control plane of an HA topology (three of them must fit next to other sessions)
    worker: tuple[int, str] = (2, "2Gi")
    vm_overhead_mib: int = 300
    max_sessions: int | None = None        # None: derived from free memory
    ssh_ready_timeout: int = 480          # VM boot to ssh: 40 s idle, up to about 250 s measured under load (v0.2)
    cluster_ready_timeout: int = 420

    @staticmethod
    def from_env(env=os.environ) -> "KubeVirtSettings":
        s = KubeVirtSettings()
        s.image = env.get("KA_GOLDEN_IMAGE", s.image)
        s.platform_ns = env.get("KA_PLATFORM_NAMESPACE", s.platform_ns)
        s.kubeconfig = env.get("KA_KUBECONFIG") or None
        s.work_dir = Path(env.get("KA_WORK_DIR", str(s.work_dir)))
        if env.get("KA_MAX_SESSIONS"):
            s.max_sessions = int(env["KA_MAX_SESSIONS"])
        return s


def cpu_milli(q: str) -> int:
    """A Kubernetes CPU quantity ("2", "500m", "1.5") in millicores; anything else counts as 0."""
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(m?)", q or "")
    if not m:
        return 0
    return int(float(m.group(1)) * (1 if m.group(2) else 1000))


def mem_mib(q: str) -> int:
    m = re.fullmatch(r"(\d+)(Gi|Mi|Ki)?", q)
    n, unit = int(m.group(1)), m.group(2) or ""
    return {"Gi": n * GIB, "Mi": n, "Ki": n // 1024, "": n // (1024 * 1024)}[unit]


class Runner:
    """Subprocess wrapper; tests replace it."""

    def run(self, argv: list[str], *, input: str | None = None, timeout: int = 60,
            env: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([str(a) for a in argv], input=input, capture_output=True, text=True,
                              errors="replace", timeout=timeout, env=env)   # a binary file on a node must not crash a check


def namespace_for(session_id: str) -> str:
    return "ka-s-" + re.sub(r"[^a-z0-9]", "", session_id.lower())[:12]


def label_safe(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", value)[:63] or "unknown"


# ----------------------------------------------------------------------------- manifests
def network_policies(platform_ns: str) -> list[dict]:
    """Default deny; free traffic inside the session; the platform may reach `base:22` and the node API only."""
    gw = [{"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": platform_ns}}}]
    def pol(name, spec): return {"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
                                 "metadata": {"name": name}, "spec": spec}
    return [
        pol("default-deny", {"podSelector": {}, "policyTypes": ["Ingress", "Egress"]}),
        pol("intra-namespace", {"podSelector": {}, "policyTypes": ["Ingress", "Egress"],
                                "ingress": [{"from": [{"podSelector": {}}]}], "egress": [{"to": [{"podSelector": {}}]}]}),
        pol("platform-to-base-ssh", {"podSelector": {"matchLabels": {"role": "base"}}, "policyTypes": ["Ingress"],
                                     "ingress": [{"from": gw, "ports": [{"protocol": "TCP", "port": 22}]}]}),
        # DNS to the host cluster's CoreDNS only. Without it every name lookup in the guest waits for a timeout
        # (10 s for the VM's own hostname), which made kubeadm miss its deadline. Known leak: DNS tunnelling.
        pol("allow-dns", {"podSelector": {}, "policyTypes": ["Egress"], "egress": [{"to": [{
            "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "kube-system"}},
            "podSelector": {"matchLabels": {"k8s-app": "kube-dns"}}}],
            "ports": [{"protocol": "UDP", "port": 53}, {"protocol": "TCP", "port": 53}]}]}),
        # the platform builds the cluster over ssh and later reaches the API to grade; candidates never hold its key
        pol("platform-to-node", {"podSelector": {"matchLabels": {"role": "node"}}, "policyTypes": ["Ingress"],
                                 "ingress": [{"from": gw, "ports": [{"protocol": "TCP", "port": 6443},
                                                                    {"protocol": "TCP", "port": 22}]}]}),
    ]


def vm_manifest(name: str, role: str, cpu: int, memory: str, image: str, user_data: str, session_id: str) -> dict:
    return {
        "apiVersion": "kubevirt.io/v1", "kind": "VirtualMachine",
        "metadata": {"name": name, "labels": {"kubearena.cnlab/session": label_safe(session_id)}},
        "spec": {"runStrategy": "Always", "template": {
            "metadata": {"labels": {"role": role, "kubearena.cnlab/vm": name}},
            "spec": {"domain": {"cpu": {"cores": cpu}, "resources": {"requests": {"memory": memory}},
                                "devices": {"disks": [{"name": "root", "disk": {"bus": "virtio"}},
                                                      {"name": "ci", "disk": {"bus": "virtio"}}]}},
                     "volumes": [{"name": "root", "containerDisk": {"image": image, "imagePullPolicy": "IfNotPresent"}},
                                 {"name": "ci", "cloudInitNoCloud": {"userData": user_data}}]}}},
    }


# The node's resolver must not be the HOST cluster's kube-dns (10.96.0.10): the sandbox cluster's own CoreDNS has the same
# ClusterIP, so CoreDNS would forward to itself and the `loop` plugin crash-loops it for minutes. Nothing in a sandbox
# needs upstream DNS (no internet), so the node gets an unreachable documentation address instead.
NETPLAN = ("network:\\n  version: 2\\n  ethernets:\\n    all-en:\\n      match: {name: \"e*\"}\\n      dhcp4: true\\n"
           "      dhcp4-overrides: {use-dns: false}\\n      dhcp-identifier: mac\\n      nameservers: {addresses: [192.0.2.53]}\\n")
NETPLAN_CMD = f"printf '{NETPLAN}' > /etc/netplan/01-dhcp.yaml && chmod 600 /etc/netplan/01-dhcp.yaml && netplan apply"


# Calico must use VXLAN: the host cluster's network (Cilium) drops IP-in-IP (protocol 4), so with Calico's default IPIP mode
# pods on different sandbox nodes could not reach each other.
# HA topology: haproxy on `base` balances the API servers; every host resolves `k8s-api` to `base`.
HA_ENDPOINT = "k8s-api"


def haproxy_cfg(cps: dict[str, str]) -> str:
    # health check on /readyz over TLS: a starting or restarting API server gets no traffic (a TCP check let clients hit
    # an API server that accepted connections but was not ready, and kubectl failed with EOF)
    servers = "\n".join(f"  server {n} {ip}:6443 check" for n, ip in sorted(cps.items()))
    return ("global\n  log /dev/log local0\n  daemon\n\n"
            "defaults\n  mode tcp\n  log global\n  option tcplog\n  timeout connect 5s\n  timeout client 1h\n  timeout server 1h\n\n"
            "frontend k8s-api\n  bind *:6443\n  default_backend control-planes\n\n"
            "backend control-planes\n  balance roundrobin\n  option httpchk GET /readyz\n  http-check expect status 200\n"
            f"  default-server inter 2s fall 3 rise 2 check-ssl verify none\n{servers}\n")


CALICO_APPLY = ("sed -e '/CALICO_IPV4POOL_IPIP/{n;s/value: .*/value: \"Never\"/}' "
                "-e '/CALICO_IPV4POOL_VXLAN/{n;s/value: .*/value: \"Always\"/}' /opt/cni/calico.yaml "
                "| kubectl apply -f - >/dev/null")


def cloud_init(hostname: str, pubkeys: list[str]) -> str:
    keys = "\n".join(f"      - {json.dumps(k)}" for k in pubkeys)
    return ("#cloud-config\n"
            f"hostname: {hostname}\n"
            "manage_etc_hosts: localhost\n"
            f"bootcmd:\n  - {json.dumps(NETPLAN_CMD)}\n"
            "users:\n  - name: ubuntu\n    sudo: \"ALL=(ALL) NOPASSWD:ALL\"\n    shell: /bin/bash\n"
            f"    ssh_authorized_keys:\n{keys}\n")


# ----------------------------------------------------------------------------- sandbox
class KubeVirtSandbox:
    def __init__(self, provider: "KubeVirtProvider", session_id: str, ns: str):
        self.p, self.session_id, self.id = provider, session_id, ns
        self.dir = provider.cfg.work_dir / ns
        self.admin_kubeconfig = self.dir / "verifier.kubeconfig"
        self.key = self.dir / "platform.key"
        self.ips: dict[str, str] = {}

    # verifier-side API
    multi_get = True      # real kubectl: `get a,b,c -A` works (the API reset uses it to collect state in one call)

    def kubectl(self, *args: str, input: str | None = None, timeout: int = 60, check: bool = False):
        r = self.p.run([self.p.cfg.kubectl, "--kubeconfig", str(self.admin_kubeconfig), *args],
                       input=input, timeout=timeout)
        if check and r.returncode:
            raise RuntimeError(f"kubectl {' '.join(args)} failed: {r.stderr.strip()[-400:]}")
        return r

    def run_setup(self, script: Path, env_extra: dict) -> None:
        env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "HOME": str(self.dir),
               "KUBECONFIG": str(self.admin_kubeconfig), "LANG": "C.UTF-8",
               "KA_NODE_EXEC": str(self.write_node_exec()), "KA_NODES": " ".join(self.ips), **env_extra}
        r = self.p.runner.run(["bash", "-eu", str(script)], timeout=300, env=env)
        if r.returncode:
            raise RuntimeError(f"setup script failed ({r.returncode}): {(r.stderr or r.stdout).strip()[-500:]}")

    def snapshot_namespace(self, ns: str) -> str:
        return self.kubectl("-n", ns, "get", "deploy,rs,pods,svc,endpointslices,cm,pvc,sa,role,rolebinding,"
                            "networkpolicy,ingress,hpa,job,cronjob,ds,sts", "-o", "yaml").stdout

    def targets(self) -> list[Target]:
        return [Target(n, "base" if n == "base" else "node") for n in self.ips]

    def terminal_argv(self, target: str) -> list[str]:
        if target not in self.ips:
            raise KeyError(target)
        base = [self.p.cfg.ssh, "-i", str(self.key), "-o", "StrictHostKeyChecking=no",
                "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "-tt", f"ubuntu@{self.ips['base']}"]
        # the candidate reaches the cluster hosts from `base`, as in the exam
        return base if target == "base" else base + [f"ssh -tt {target}"]

    def exec_argv(self, target: str, command: str) -> list[str]:
        if target not in self.ips:
            raise KeyError(target)
        inner = "bash -lc " + shlex.quote(command)
        # same path as the terminal: the platform reaches `base`; the other hosts are reached from `base`
        remote = inner if target == "base" else "ssh -o BatchMode=yes -o LogLevel=ERROR " + target + " " + shlex.quote(inner)
        return [self.p.cfg.ssh, "-i", str(self.key), "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
                "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR",
                f"ubuntu@{self.ips['base']}", remote]

    def fingerprint(self) -> dict:
        return {"backend": "kubevirt", "image": self.p.cfg.image, "namespace": self.id, "vms": dict(self.ips)}

    # node exec channel: the platform key never leaves the platform pod; candidates reach the nodes from `base`
    # with their own key, setup scripts and node.* checks go through here.
    def node_exec(self, host: str, command: str, *, root: bool = True, input: str | None = None, timeout: int = 60):
        """Run `command` (bash -c) on `host` (base, cp-1, w-N), as root through sudo unless root=False."""
        if host not in self.ips:
            raise KeyError(host)
        return self.ssh_run(host, ("sudo -n " if root else "") + "bash -c " + shlex.quote(command),
                            input=input, timeout=timeout)

    def write_node_exec(self) -> Path:
        """Helper for setup scripts: `$KA_NODE_EXEC [-u] <host> <command...>` (stdin is forwarded; root unless -u)."""
        hosts = "\n".join(f"  {h}) ip={ip};;" for h, ip in sorted(self.ips.items()))
        body = ("#!/bin/bash\n# generated per run_setup; usage: nodex [-u] <host> <command...>\n"
                "u=root; if [ \"${1:-}\" = -u ]; then u=user; shift; fi\n"
                "h=${1:?host}; shift\n"
                f"case \"$h\" in\n{hosts}\n  *) echo \"nodex: unknown host $h\" >&2; exit 2;;\nesac\n"
                "if [ $u = root ]; then pre='sudo -n bash -c'; else pre='bash -c'; fi\n"
                f"exec {shlex.quote(self.p.cfg.ssh)} -i {shlex.quote(str(self.key))} -o BatchMode=yes -o ConnectTimeout=5 "
                "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR "
                "ubuntu@$ip \"$pre $(printf '%q' \"$*\")\"\n")
        f = self.dir / "nodex"
        f.write_text(body)
        os.chmod(f, 0o700)
        return f

    # helpers
    def ssh_run(self, host: str, command: str, *, input: str | None = None, timeout: int = 120):
        return self.p.run([self.p.cfg.ssh, "-i", str(self.key), "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
                           "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
                           "-o", "LogLevel=ERROR", f"ubuntu@{self.ips[host]}", command], input=input, timeout=timeout)


# ----------------------------------------------------------------------------- provider
class KubeVirtProvider:
    name = "kubevirt"

    def __init__(self, cfg: KubeVirtSettings | None = None, runner: Runner | None = None):
        self.cfg = cfg or KubeVirtSettings.from_env()
        self.runner = runner or Runner()
        self.cfg.work_dir.mkdir(parents=True, exist_ok=True)

    # kubectl against the HOST cluster (the one running KubeVirt)
    def run(self, argv: list[str], **kw) -> subprocess.CompletedProcess:
        if argv and argv[0] == self.cfg.kubectl and self.cfg.kubeconfig:
            argv = [argv[0], "--kubeconfig", self.cfg.kubeconfig, *argv[1:]]
        return self.runner.run(argv, **kw)

    def kube(self, *args: str, input: str | None = None, timeout: int = 60, check: bool = True):
        r = self.run([self.cfg.kubectl, *args], input=input, timeout=timeout)
        if check and r.returncode:
            raise RuntimeError(f"kubectl {' '.join(args[:4])}... failed: {r.stderr.strip()[-400:]}")
        return r

    def apply(self, doc: dict | list, ns: str | None = None) -> None:
        docs = doc if isinstance(doc, list) else [doc]
        body = "\n---\n".join(json.dumps(d) for d in docs)
        self.kube(*(["-n", ns] if ns else []), "apply", "-f", "-", input=body)

    # ---- provisioning
    def provision(self, spec: SandboxSpec, progress: Callable[[str], None]):
        ns = namespace_for(spec.session_id)
        sb = KubeVirtSandbox(self, spec.session_id, ns)
        sb.dir.mkdir(parents=True, exist_ok=True)
        try:
            progress(f"creating namespace {ns}")
            self.apply({"apiVersion": "v1", "kind": "Namespace", "metadata": {
                "name": ns, "labels": {"kubearena.cnlab/managed": "true", "kubearena.cnlab/session": label_safe(spec.session_id),
                                       "kubearena.cnlab/owner": label_safe(spec.owner), **spec.labels},
                "annotations": {"kubearena.cnlab/owner": spec.owner, "kubearena.cnlab/created": str(int(time.time())),
                                "kubearena.cnlab/ttl": str(spec.ttl_seconds), "kubearena.cnlab/workers": str(spec.workers),
                                "kubearena.cnlab/control-planes": str(spec.control_planes)}}})
            self.apply(network_policies(self.cfg.platform_ns), ns)
            self._keys(sb)
            self._boot_cluster(sb, spec, progress)
            self._save_secret(sb)
            return sb
        except Exception:
            if os.environ.get("KA_KEEP_FAILED") == "1":   # debugging aid: leave the sandbox for inspection
                progress(f"provisioning failed; keeping {ns} (KA_KEEP_FAILED=1)")
            else:
                self.destroy(ns)
            raise

    def _keys(self, sb: KubeVirtSandbox) -> None:
        for name in ("platform.key", "candidate.key"):
            f = sb.dir / name
            if not f.exists():
                self.runner.run([self.cfg.ssh_keygen, "-q", "-t", "ed25519", "-N", "", "-f", str(f)], timeout=20)
        os.chmod(sb.key, 0o600)

    def _pub(self, sb, name: str) -> str:
        f = sb.dir / f"{name}.key.pub"
        if not f.exists():     # a re-attached sandbox (platform restart) has only the private keys from the Secret
            r = self.runner.run([self.cfg.ssh_keygen, "-y", "-f", str(sb.dir / f"{name}.key")], timeout=20)
            if r.returncode:
                raise RuntimeError(f"cannot derive {f.name}: {r.stderr.strip()[-200:]}")
            f.write_text(r.stdout.strip() + "\n")
        return f.read_text().strip()

    def _create_vm(self, sb, name, role, size, spec_pub):
        cpu, mem = size
        self.apply(vm_manifest(name, role, cpu, mem, self.cfg.image, cloud_init(name, spec_pub), sb.session_id), sb.id)

    def _vm_ip(self, sb, name) -> str:
        r = self.kube("-n", sb.id, "get", "vmi", name, "-o", "jsonpath={.status.interfaces[0].ipAddress}", check=False)
        return r.stdout.strip()

    def _wait_ssh(self, sb, name, progress) -> None:
        t0 = time.time()
        while time.time() - t0 < self.cfg.ssh_ready_timeout:
            ip = self._vm_ip(sb, name)
            if ip:
                sb.ips[name] = ip
                if sb.ssh_run(name, "true", timeout=15).returncode == 0:
                    progress(f"{name} reachable ({ip}) after {int(time.time() - t0)}s")
                    return
            time.sleep(2)
        raise TimeoutError(f"{name} did not become reachable in {self.cfg.ssh_ready_timeout}s")

    def _boot_cluster(self, sb: KubeVirtSandbox, spec: SandboxSpec, progress) -> None:
        cand_pub = self._pub(sb, "candidate")
        plat_pub = self._pub(sb, "platform")
        cps = [f"cp-{i}" for i in range(1, max(1, spec.control_planes) + 1)]
        workers = [f"w-{i}" for i in range(1, spec.workers + 1)]
        nodes = cps + workers
        ha = len(cps) > 1
        progress("creating VMs: base " + " ".join(nodes))
        self._create_vm(sb, "base", "base", self.cfg.base, [plat_pub])
        for c in cps:
            self._create_vm(sb, c, "node", self.cfg.ha_cp if ha else self.cfg.cp, [plat_pub, cand_pub])
        for w in workers:
            self._create_vm(sb, w, "node", self.cfg.worker, [plat_pub, cand_pub])
        for name in ["base"] + nodes:
            self._wait_ssh(sb, name, progress)
        # podman (golden image v5+) ships /etc/cni/net.d/87-podman-bridge.conflist; on a cluster node containerd uses it
        # until Calico writes its own config, so the first pods (CoreDNS...) land on podman's bridge: no cross-node
        # routing, no NetworkPolicy. base keeps it (podman runs the in-sandbox registry there).
        for n in nodes:
            r = sb.ssh_run(n, "sudo rm -f /etc/cni/net.d/87-podman-bridge.conflist", timeout=30)
            if r.returncode:
                raise RuntimeError(f"could not remove podman's CNI config on {n}")
        cp = sb.ips["cp-1"]
        ha_flags = ""
        if ha:
            self._setup_lb(sb, cps, nodes, progress)
            ha_flags = f"--control-plane-endpoint {HA_ENDPOINT}:6443 --upload-certs "
        progress("kubeadm init")
        init = (f"sudo kubeadm init --kubernetes-version \"$(kubeadm version -o short)\" --node-name cp-1 "
                f"--apiserver-advertise-address {cp} --apiserver-cert-extra-sans {cp} " + ha_flags +
                "--pod-network-cidr 192.168.0.0/16 --ignore-preflight-errors=NumCPU >/tmp/init.log 2>&1 "
                "&& mkdir -p ~/.kube && sudo cp /etc/kubernetes/admin.conf ~/.kube/config && sudo chown ubuntu: ~/.kube/config "
                "&& " + CALICO_APPLY + " && sed \'s#image: busybox *$#image: docker.io/library/busybox:1.36.1#\' /opt/cni/local-path.yaml | kubectl apply -f - >/dev/null")
        r = sb.ssh_run("cp-1", init, timeout=300)
        if r.returncode:
            tail = sb.ssh_run("cp-1", "tail -5 /tmp/init.log", timeout=20).stdout
            raise RuntimeError(f"kubeadm init failed: {tail.strip()[-400:]}")
        if ha or workers:
            join = sb.ssh_run("cp-1", "sudo kubeadm token create --ttl 30m --print-join-command", timeout=30).stdout.strip()
        if ha:   # one member at a time: each control plane adds an etcd member
            key = sb.ssh_run("cp-1", "sudo kubeadm init phase upload-certs --upload-certs 2>/dev/null | tail -1", timeout=60).stdout.strip()
            if not re.fullmatch(r"[0-9a-f]{64}", key):
                raise RuntimeError("could not upload the control-plane certificates")
            for c in cps[1:]:
                progress(f"joining {c} as a control plane")
                rj = sb.ssh_run(c, f"sudo {join} --control-plane --certificate-key {key} --apiserver-advertise-address {sb.ips[c]} "
                                   f"--node-name {c} >/tmp/join.log 2>&1 && mkdir -p ~/.kube && sudo cp /etc/kubernetes/admin.conf "
                                   "~/.kube/config && sudo chown ubuntu: ~/.kube/config", timeout=420)
                if rj.returncode:
                    tail = sb.ssh_run(c, "tail -5 /tmp/join.log", timeout=20).stdout
                    raise RuntimeError(f"control-plane join of {c} failed: {tail.strip()[-300:]}")
        if not workers:
            sb.ssh_run("cp-1", "kubectl taint nodes --all node-role.kubernetes.io/control-plane- >/dev/null 2>&1 || true")
        else:
            for w in workers:
                progress(f"joining {w}")
                rj = sb.ssh_run(w, f"sudo {join} --node-name {w} >/tmp/join.log 2>&1", timeout=180)
                if rj.returncode:
                    raise RuntimeError(f"join of {w} failed")
        self._wait_ready(sb, len(nodes), progress)
        if ha:
            self._wait_endpoint_stable(sb, progress)
        # verifier identity: minted on the node, kept outside the VMs
        kc = sb.ssh_run("cp-1", "sudo kubeadm kubeconfig user --client-name kubearena-verifier --org system:masters", timeout=30)
        if kc.returncode or "server:" not in kc.stdout:
            raise RuntimeError("could not mint the verifier kubeconfig")
        # the platform reaches node API servers directly (its NetworkPolicy opens 6443 on nodes, not on `base`)
        sb.admin_kubeconfig.write_text(re.sub(r"(?m)^(\s*server: ).*$", rf"\g<1>https://{cp}:6443", kc.stdout) if ha else kc.stdout)
        os.chmod(sb.admin_kubeconfig, 0o600)
        self._probe(sb, bool(workers))
        self._prepare_base(sb, nodes, cand_pub)

    def _setup_lb(self, sb, cps: list[str], nodes: list[str], progress) -> None:
        """haproxy on `base` in front of every control plane; `k8s-api` resolves to `base` on every host."""
        progress("load balancer on base (haproxy, k8s-api:6443)")
        cfg = haproxy_cfg({c: sb.ips[c] for c in cps})
        r = sb.ssh_run("base", "command -v haproxy >/dev/null && sudo tee /etc/haproxy/haproxy.cfg >/dev/null && "
                       "sudo haproxy -c -f /etc/haproxy/haproxy.cfg >/dev/null && sudo systemctl enable --now haproxy >/dev/null 2>&1 "
                       "&& sudo systemctl restart haproxy", input=cfg, timeout=60)
        if r.returncode:
            raise RuntimeError("haproxy on base failed (golden image v5 or later provides haproxy): " + r.stderr.strip()[-200:])
        line = f"{sb.ips['base']} {HA_ENDPOINT}"
        for h in ["base"] + nodes:
            sb.ssh_run(h, f"echo {shlex.quote(line)} | sudo tee -a /etc/hosts >/dev/null", timeout=30)

    def _wait_endpoint_stable(self, sb, progress, need: int = 5) -> None:
        """After the last control-plane join the API servers restart for a while: wait until k8s-api answers `need` times
        in a row, so scenario setups do not start against a flapping endpoint."""
        t0, ok = time.time(), 0
        while time.time() - t0 < self.cfg.cluster_ready_timeout:
            r = sb.ssh_run("cp-1", f"kubectl --request-timeout=5s --server https://{HA_ENDPOINT}:6443 get --raw /readyz", timeout=20)
            ok = ok + 1 if r.returncode == 0 and r.stdout.strip() == "ok" else 0
            if ok >= need:
                progress(f"{HA_ENDPOINT}:6443 stable after {int(time.time() - t0)}s")
                return
            time.sleep(2)
        raise TimeoutError(f"{HA_ENDPOINT}:6443 did not become stable")

    def _wait_ready(self, sb, expected: int, progress) -> None:
        t0 = time.time()
        while time.time() - t0 < self.cfg.cluster_ready_timeout:
            r = sb.ssh_run("cp-1", "kubectl get nodes --no-headers 2>/dev/null | grep -c ' Ready'", timeout=20)
            if r.stdout.strip() == str(expected):
                r2 = sb.ssh_run("cp-1", "kubectl -n local-path-storage get deploy local-path-provisioner "
                                "-o jsonpath='{.status.readyReplicas}' 2>/dev/null", timeout=20)
                if r2.stdout.strip().strip("'") == "1":
                    progress(f"cluster ready: {expected} node(s) after {int(time.time() - t0)}s")
                    return
            time.sleep(3)
        raise TimeoutError("the cluster did not become Ready")

    def _probe(self, sb, has_workers: bool) -> None:
        sb.kubectl("create", "namespace", PROBE_NS, check=True)
        self._ensure_probe(sb, has_workers)

    def _ensure_probe(self, sb, has_workers: bool) -> None:
        """The verifier's client pod. It must outlive any sandbox: a warm-pool cluster can idle for days, and the former
        `sleep 86400` left a Succeeded pod after 24 h that no check could exec into. Recreated when it is not Running."""
        r = sb.kubectl("-n", PROBE_NS, "get", "pod", PROBE_POD, "-o", "jsonpath={.status.phase}")
        if r.returncode == 0 and r.stdout.strip() == "Running":
            return
        sb.kubectl("-n", PROBE_NS, "delete", "pod", PROBE_POD, "--ignore-not-found", "--grace-period=0", "--force")
        overrides = []
        if has_workers:  # keep the verifier's client off the nodes that scenarios drain or cordon
            overrides = ["--overrides=" + json.dumps({"spec": {
                "nodeSelector": {"node-role.kubernetes.io/control-plane": ""},
                "tolerations": [{"key": "node-role.kubernetes.io/control-plane", "operator": "Exists", "effect": "NoSchedule"}]}})]
        sb.kubectl("-n", PROBE_NS, "run", PROBE_POD, f"--image={PROBE_IMAGE}", "--image-pull-policy=IfNotPresent",
                   "--restart=Never", *overrides, "--", "sh", "-c", "trap 'exit 0' TERM; while :; do sleep 3600 & wait $!; done",
                   check=True)
        sb.kubectl("-n", PROBE_NS, "wait", "--for=condition=Ready", f"pod/{PROBE_POD}", "--timeout=120s",
                   check=True, timeout=150)

    def _prepare_base(self, sb, nodes, cand_pub) -> None:
        hosts = "\n".join(f"{sb.ips[n]} {n}" for n in nodes)
        cfg = "\n".join(f"Host {n}\n  HostName {sb.ips[n]}\n  User ubuntu\n  StrictHostKeyChecking no\n  UserKnownHostsFile /dev/null\n  LogLevel ERROR" for n in nodes)
        script = (f"set -e; mkdir -p ~/.ssh; chmod 700 ~/.ssh; cat > ~/.ssh/id_ed25519; chmod 600 ~/.ssh/id_ed25519; "
                  f"printf '%s\\n' {shlex.quote(cfg)} > ~/.ssh/config; chmod 600 ~/.ssh/config; "
                  f"printf '%s\\n' {shlex.quote(hosts)} | sudo tee -a /etc/hosts >/dev/null")
        r = sb.ssh_run("base", script, input=(sb.dir / "candidate.key").read_text(), timeout=30)
        if r.returncode:
            raise RuntimeError(f"preparing base failed: {r.stderr.strip()[-300:]}")
        node_hosts = hosts + f"\n{sb.ips['base']} base"   # nodes reach base too (in-sandbox registry base:5000)
        for n in nodes:  # name resolution between cluster hosts
            sb.ssh_run(n, f"printf '%s\\n' {shlex.quote(node_hosts)} | sudo tee -a /etc/hosts >/dev/null", timeout=30)
        # the candidate works from `base` like from the exam workstation: kubectl and helm there reach the cluster
        kc = sb.ssh_run("cp-1", "sudo cat /etc/kubernetes/admin.conf", timeout=30)
        if kc.returncode or "server:" not in kc.stdout:
            raise RuntimeError("could not read the cluster kubeconfig for base")
        r = sb.ssh_run("base", "mkdir -p ~/.kube && cat > ~/.kube/config && chmod 600 ~/.kube/config", input=kc.stdout, timeout=30)
        if r.returncode:
            raise RuntimeError(f"installing the kubeconfig on base failed: {r.stderr.strip()[-300:]}")

    # ---- persistence across platform restarts
    def _secret_name(self, ns: str) -> str:
        return f"ka-keys-{ns}"

    def _save_secret(self, sb) -> None:
        files = {"platform.key": sb.key, "candidate.key": sb.dir / "candidate.key", "verifier.kubeconfig": sb.admin_kubeconfig}
        args = ["-n", self.cfg.platform_ns, "create", "secret", "generic", self._secret_name(sb.id), "--dry-run=client",
                "-o", "yaml"] + [f"--from-file={k}={v}" for k, v in files.items()]
        manifest = self.kube(*args).stdout
        self.kube("apply", "-f", "-", input=manifest)
        self.kube("-n", self.cfg.platform_ns, "label", "secret", self._secret_name(sb.id),
                  f"kubearena.cnlab/session={label_safe(sb.session_id)}", "--overwrite")

    def attach(self, sandbox_id: str):
        ns = sandbox_id
        meta = json.loads(self.kube("get", "ns", ns, "-o", "json").stdout)["metadata"]
        sb = KubeVirtSandbox(self, meta["labels"]["kubearena.cnlab/session"], ns)
        sb.dir.mkdir(parents=True, exist_ok=True)
        sec = json.loads(self.kube("-n", self.cfg.platform_ns, "get", "secret", self._secret_name(ns), "-o", "json").stdout)
        import base64
        for k, f in {"platform.key": sb.key, "candidate.key": sb.dir / "candidate.key",
                     "verifier.kubeconfig": sb.admin_kubeconfig}.items():
            f.write_bytes(base64.b64decode(sec["data"][k])); os.chmod(f, 0o600)
        vmis = json.loads(self.kube("-n", ns, "get", "vmi", "-o", "json").stdout)["items"]
        for v in vmis:
            ip = (v["status"].get("interfaces") or [{}])[0].get("ipAddress")
            if ip:
                sb.ips[v["metadata"]["name"]] = ip
        return sb

    def adopt(self, sandbox_id: str, session_id: str, owner: str, ttl_seconds: int):
        """Hand a sandbox to another owner/session id (the warm pool uses this); returns the re-attached sandbox."""
        ns = sandbox_id
        self.kube("label", "ns", ns, f"kubearena.cnlab/session={label_safe(session_id)}",
                  f"kubearena.cnlab/owner={label_safe(owner)}", "--overwrite")
        self.kube("annotate", "ns", ns, f"kubearena.cnlab/owner={owner}", f"kubearena.cnlab/created={int(time.time())}",
                  f"kubearena.cnlab/ttl={ttl_seconds}", "--overwrite")
        self.kube("-n", self.cfg.platform_ns, "label", "secret", self._secret_name(ns),
                  f"kubearena.cnlab/session={label_safe(session_id)}", "--overwrite")
        sb = self.attach(sandbox_id)
        self._ensure_probe(sb, any(n.startswith("w-") for n in sb.ips))   # an idle pool cluster may be days old
        return sb

    def recreate(self, sb: KubeVirtSandbox, progress):
        progress("deleting VMs")
        # the topology comes from the namespace annotations written at provision time, not from the VMs that answered:
        # after a recreate that failed half-way some hosts are missing from sb.ips
        ann = json.loads(self.kube("get", "ns", sb.id, "-o", "json").stdout)["metadata"].get("annotations", {})
        workers = int(ann.get("kubearena.cnlab/workers", len([n for n in sb.ips if n.startswith("w-")])))
        cps = int(ann.get("kubearena.cnlab/control-planes", len([n for n in sb.ips if n.startswith("cp-")]) or 1))
        self.kube("-n", sb.id, "delete", "vm", "--all", "--wait=true", timeout=180)
        sb.ips.clear()
        spec = SandboxSpec(session_id=sb.session_id, owner="", workers=workers, control_planes=cps)
        self._boot_cluster(sb, spec, progress)
        self._save_secret(sb)
        return sb

    def destroy(self, sandbox_id: str) -> None:
        self.kube("delete", "ns", sandbox_id, "--ignore-not-found", "--wait=false", check=False)
        self.kube("-n", self.cfg.platform_ns, "delete", "secret", self._secret_name(sandbox_id), "--ignore-not-found", check=False)
        shutil.rmtree(self.cfg.work_dir / sandbox_id, ignore_errors=True)

    def list_owned(self, include_exempt: bool = False) -> list[SandboxRef]:
        """Sandboxes the sweeper may destroy. Namespaces labelled `kubearena.cnlab/exempt=true` (selftest runs) are skipped
        unless `include_exempt` is set, which capacity accounting uses."""
        r = self.kube("get", "ns", "-l", "kubearena.cnlab/managed=true", "-o", "json", check=False)
        if r.returncode:
            return []
        out = []
        for it in json.loads(r.stdout)["items"]:
            md = it["metadata"]
            if md.get("deletionTimestamp"):
                continue
            if md.get("labels", {}).get("kubearena.cnlab/exempt") == "true" and not include_exempt:
                continue
            ann = md.get("annotations", {})
            out.append(SandboxRef(md["name"], md["labels"].get("kubearena.cnlab/session", ""), ann.get("kubearena.cnlab/owner", ""),
                                  float(ann.get("kubearena.cnlab/created", "0"))))
        return out

    def capacity(self) -> Capacity:
        nodes = json.loads(self.kube("get", "nodes", "-o", "json").stdout)["items"]
        pods = json.loads(self.kube("get", "pods", "-A", "-o", "json", timeout=90).stdout)["items"]
        req: dict[str, int] = {}
        cpu_req: dict[str, int] = {}
        for p in pods:
            if p["status"].get("phase") in ("Succeeded", "Failed") or not p["spec"].get("nodeName"):
                continue
            m = sum(mem_mib(c.get("resources", {}).get("requests", {}).get("memory", "0")) for c in p["spec"]["containers"]
                    if re.fullmatch(r"\d+(Gi|Mi|Ki)?", c.get("resources", {}).get("requests", {}).get("memory", "0") or "0"))
            req[p["spec"]["nodeName"]] = req.get(p["spec"]["nodeName"], 0) + m
            c = sum(cpu_milli(c.get("resources", {}).get("requests", {}).get("cpu", "0")) for c in p["spec"]["containers"])
            cpu_req[p["spec"]["nodeName"]] = cpu_req.get(p["spec"]["nodeName"], 0) + c
        info, free = [], 0
        for n in nodes:
            if n["spec"].get("taints") and any(t["key"].endswith("control-plane") for t in n["spec"]["taints"]):
                continue
            alloc = int(re.sub(r"\D", "", n["status"]["allocatable"]["memory"])) // 1024  # Ki -> MiB
            used = req.get(n["metadata"]["name"], 0)
            info.append({"name": n["metadata"]["name"], "memory_allocatable_mib": alloc, "memory_requested_mib": used,
                         "cpu_allocatable_m": cpu_milli(n["status"]["allocatable"].get("cpu", "0")),
                         "cpu_requested_m": cpu_req.get(n["metadata"]["name"], 0)})
            free += max(0, int(alloc * 0.95) - used)
        active = len(self.list_owned(include_exempt=True))
        per = sum(mem_mib(m) + self.cfg.vm_overhead_mib for _, m in (self.cfg.base, self.cfg.cp))
        mx = self.cfg.max_sessions if self.cfg.max_sessions is not None else active + free // per
        return Capacity(max_sessions=mx, active_sessions=active, nodes=info)
