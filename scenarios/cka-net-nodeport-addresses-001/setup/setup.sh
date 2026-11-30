#!/usr/bin/env bash
# Injects the fault as verifier-admin. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*, KA_FIXTURES.
set -euo pipefail
N="$KA_NODE_EXEC"
kubectl -n kube-system get configmap kube-proxy -o jsonpath='{.data.config\.conf}' | grep -q '^nodePortAddresses: null$'
kubectl create namespace "$KA_P_NS"
kubectl apply -f "$KA_FIXTURES/apps.yaml"
kubectl -n "$KA_P_NS" rollout status deployment/"$KA_P_APP" --timeout=150s
kubectl -n "$KA_P_NS" rollout status deployment/tester --timeout=150s
nodeport() { "$N" -u base "curl -s -m 3 http://cp-1:$KA_P_NP/" | grep -q "$KA_P_APP-ok"; }
for i in $(seq 1 30); do nodeport && break; [ "$i" = 30 ] && { echo "the node port does not answer before the fault" >&2; exit 1; }; sleep 2; done
# the "hardening": node ports only on a management network the nodes are not on
kubectl -n kube-system get configmap kube-proxy -o yaml \
  | sed "s#^\\(\\s*\\)nodePortAddresses: null\$#\\1nodePortAddresses:\\n\\1- $KA_P_MGMT#" | kubectl replace -f -
kubectl -n kube-system get configmap kube-proxy -o jsonpath='{.data.config\.conf}' | grep -qx -- "- $KA_P_MGMT"
# kube-proxy exits when its mounted config changes; restart only after the kubelet has synced the new file,
# otherwise the fresh pod restarts once more right after the rollout and the setup checks see it not ready
for i in $(seq 1 60); do
  "$N" cp-1 "grep -qx -- '- $KA_P_MGMT' /var/lib/kubelet/pods/*/volumes/kubernetes.io~configmap/kube-proxy/config.conf" && break
  [ "$i" = 60 ] && { echo "the new kube-proxy config never reached the node" >&2; exit 1; }; sleep 3
done
kubectl -n kube-system rollout restart daemonset/kube-proxy
kubectl -n kube-system rollout status daemonset/kube-proxy --timeout=150s
ok=0
for i in $(seq 1 60); do   # ready and stable for 3 checks in a row
  r=$(kubectl -n kube-system get daemonset kube-proxy -o jsonpath='{.status.numberReady}/{.status.desiredNumberScheduled}')
  if [ "${r%/*}" = "${r#*/}" ]; then ok=$((ok + 1)); else ok=0; fi
  [ "$ok" -ge 3 ] && break; sleep 5
done
for i in $(seq 1 45); do nodeport || exit 0; sleep 2; done
echo "the node port still answers after the change" >&2; exit 1
