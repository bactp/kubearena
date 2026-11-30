#!/usr/bin/env bash
# Prepares the initial state as verifier-admin. Inputs: KUBECONFIG, KA_P_*, KA_FIXTURES.
set -euo pipefail
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=180s
kubectl create namespace "$KA_P_NS"
kubectl create namespace "$KA_P_NS-dns"
kubectl apply -f "$KA_FIXTURES/resolver.yaml"
# the team's DNS server runs the CoreDNS image that the cluster already has
IMG=$(kubectl -n kube-system get deployment coredns -o jsonpath='{.spec.template.spec.containers[0].image}')
cat <<EOD | kubectl apply -f -
apiVersion: apps/v1
kind: Deployment
metadata: {name: resolver, namespace: $KA_P_NS-dns}
spec:
  replicas: 1
  selector: {matchLabels: {app: resolver}}
  template:
    metadata: {labels: {app: resolver}}
    spec:
      containers:
        - name: coredns
          image: $IMG
          imagePullPolicy: IfNotPresent
          args: ["-conf", "/etc/coredns/Corefile"]
          ports:
            - {containerPort: 1053, protocol: UDP}
            - {containerPort: 1053, protocol: TCP}
          readinessProbe:
            tcpSocket: {port: 1053}
            periodSeconds: 2
          volumeMounts:
            - {name: cfg, mountPath: /etc/coredns}
      volumes:
        - name: cfg
          configMap: {name: zone-server}
EOD
kubectl -n "$KA_P_NS-dns" rollout status deployment/resolver --timeout=120s
kubectl -n "$KA_P_NS" rollout status deployment/client --timeout=120s
podip() { kubectl -n "$KA_P_NS-dns" get pods -l app=resolver --field-selector=status.phase=Running -o jsonpath='{.items[0].status.podIP}'; }
OLD=$(podip)
# the stub domain as it was configured: pointing at the pod, not at the Service
CF=$(kubectl -n kube-system get configmap coredns -o jsonpath='{.data.Corefile}')
grep -q 'forward \. /etc/resolv.conf' <<<"$CF"
NEW_CF=$(printf '%s:53 {\n    errors\n    cache 30\n    forward . %s:1053\n}\n%s\n' "$KA_P_ZONE" "$OLD" "$CF")
kubectl -n kube-system create configmap coredns --from-literal=Corefile="$NEW_CF" --dry-run=client -o yaml | kubectl apply -f -
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=180s
ok=""
for i in $(seq 1 30); do
  if { kubectl -n ka-probe exec probe -- nslookup "$KA_P_H1.$KA_P_ZONE" 2>/dev/null || true; } | grep -q "10.$KA_P_OCT.9.11"; then ok=1; break; fi
  sleep 2
done
[ -n "$ok" ] || { echo "the stub domain never worked" >&2; kubectl -n "$KA_P_NS-dns" logs deploy/resolver --tail=20 >&2 || true; exit 1; }
# the DNS server is redeployed: its pod gets a new address
for i in 1 2 3 4; do
  kubectl -n "$KA_P_NS-dns" delete pods -l app=resolver --wait=true
  kubectl -n "$KA_P_NS-dns" rollout status deployment/resolver --timeout=120s
  sleep 2
  [ "$(podip)" != "$OLD" ] && break
done
[ "$(podip)" != "$OLD" ] || { echo "the resolver pod kept its address" >&2; exit 1; }
# wait out the stub block's cache, then require three misses in a row
sleep 35
miss=0
for i in $(seq 1 40); do
  if { kubectl -n ka-probe exec probe -- nslookup "$KA_P_H1.$KA_P_ZONE" 2>/dev/null || true; } | grep -q "10.$KA_P_OCT.9.11"; then miss=0; else miss=$((miss + 1)); fi
  [ "$miss" -ge 3 ] && exit 0
  sleep 3
done
echo "the stale stub domain still answers" >&2; exit 1
