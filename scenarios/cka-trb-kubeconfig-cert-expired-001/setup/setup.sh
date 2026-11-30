#!/usr/bin/env bash
# Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*. Replaces the client certificate embedded in scheduler.conf by one that has expired.
set -euo pipefail
N="$KA_NODE_EXEC"
trap 'echo "setup failed at line $LINENO" >&2; "$N" cp-1 "ls /usr/local/bin; ls -d /var/backups/etcd" >&2 || true' ERR
"$N" cp-1 'bash -xs' <<'EOF'
set -euo pipefail
K=/etc/kubernetes/scheduler.conf
grep -q 'client-certificate-data:' "$K" && grep -q 'client-key-data:' "$K"
d=$(mktemp -d); cd "$d"
awk '/client-key-data:/{print $2}' "$K" | base64 -d > k.pem
openssl req -new -key k.pem -subj /CN=system:kube-scheduler -out c.csr
: > index.txt; echo 01 > serial
cat > ca.cnf <<'EOC'
[ca]
default_ca = CA
[CA]
database = ./index.txt
new_certs_dir = .
serial = ./serial
default_md = sha256
policy = pol
unique_subject = no
x509_extensions = ext
[pol]
commonName = supplied
[ext]
extendedKeyUsage = clientAuth
keyUsage = critical, digitalSignature, keyEncipherment
EOC
openssl ca -batch -config ca.cnf -cert /etc/kubernetes/pki/ca.crt -keyfile /etc/kubernetes/pki/ca.key -in c.csr -out new.crt -startdate 20240101000000Z -enddate 20240201000000Z -notext >/dev/null 2>&1
! openssl x509 -in new.crt -noout -checkend 0 >/dev/null
b=$(base64 -w0 < new.crt)
sed -i "s#^\( *client-certificate-data:\).*#\1 $b#" "$K"
cd /; rm -rf "$d"
crictl rm -f $(crictl ps --name kube-scheduler -q) >/dev/null
EOF
kubectl create namespace "$KA_P_NS"
kubectl -n "$KA_P_NS" create deployment "$KA_P_APP" --image=busybox:1.36.1 --replicas=2 -- sleep 3600
# both pods must exist and stay unplaced for a while (the old scheduler instance is gone, the new one cannot authenticate)
sleep 25
for i in $(seq 1 30); do
  n=$(kubectl -n "$KA_P_NS" get pods --no-headers 2>/dev/null | grep -c Pending || true)
  [ "$n" -eq 2 ] && break
  sleep 3
done
[ "$n" -eq 2 ] || { echo "the pods did not stay Pending" >&2; exit 1; }
