# Must FAIL: selectors end up right, but both Services were deleted and re-created (UID guard).
kubectl -n {{ns}} delete service {{a}} {{b}}
kubectl -n {{ns}} expose deployment {{a}} --name={{a}} --port=80 --target-port={{port}}
kubectl -n {{ns}} expose deployment {{b}} --name={{b}} --port=80 --target-port={{port}}
