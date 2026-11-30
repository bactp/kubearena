#!/usr/bin/env bash
# Thin wrapper: grade a live lab. Usage: kubearena lab verify cka-net-node-ip-forward-001
exec kubearena lab verify cka-net-node-ip-forward-001 "$@"
