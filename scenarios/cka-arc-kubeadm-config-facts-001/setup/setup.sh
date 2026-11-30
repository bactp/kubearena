#!/usr/bin/env bash
# Precondition check: the kubeadm ConfigMaps exist and the namespace is created. Inputs: KUBECONFIG, KA_NODE_EXEC, KA_P_*.
set -euo pipefail
kubectl -n kube-system get configmap kubeadm-config -o jsonpath='{.data.ClusterConfiguration}' | grep -q '^kubernetesVersion:'
kubectl -n kube-system get configmap kubelet-config -o jsonpath='{.data.kubelet}' | grep -q '^cgroupDriver:'
kubectl create namespace "$KA_P_NS"
