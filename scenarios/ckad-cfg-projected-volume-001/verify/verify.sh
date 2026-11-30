#!/usr/bin/env bash
# Thin wrapper: grade a live lab. Usage: kubearena lab verify ckad-cfg-projected-volume-001
exec kubearena lab verify ckad-cfg-projected-volume-001 "$@"
