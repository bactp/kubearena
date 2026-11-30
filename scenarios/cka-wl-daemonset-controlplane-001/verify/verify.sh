#!/usr/bin/env bash
# Thin wrapper: grade a live lab. Usage: kubearena lab verify cka-wl-daemonset-controlplane-001
exec kubearena lab verify cka-wl-daemonset-controlplane-001 "$@"
