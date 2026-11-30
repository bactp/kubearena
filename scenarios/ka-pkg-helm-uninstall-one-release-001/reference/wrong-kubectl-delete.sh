# Must FAIL: the objects are deleted by hand, so the release record stays and Helm still lists the release.
kubectl -n {{ns}} delete deployment/{{old}}-pulse service/{{old}}-pulse
