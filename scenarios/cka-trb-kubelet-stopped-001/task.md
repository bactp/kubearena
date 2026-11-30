Worker node `w-1` is NotReady in `kubectl get nodes`, and has been since somebody worked on that machine.

Find out why on the node itself (reach it with `ssh w-1`; you have sudo there) and bring the node back to Ready so that it also comes back by itself after the machine is restarted.

Do not delete or re-register the node object, and do not cordon it.
