#!/usr/bin/env bash
# Thin wrapper: grade a live lab. Usage: kubearena lab verify ckad-adb-deployment-named-port-001
exec kubearena lab verify ckad-adb-deployment-named-port-001 "$@"
