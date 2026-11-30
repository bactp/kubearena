#!/usr/bin/env bash
# Thin wrapper: grade a live lab. Usage: kubearena lab verify cka-arc-kubeadm-join-worker-001
exec kubearena lab verify cka-arc-kubeadm-join-worker-001 "$@"
